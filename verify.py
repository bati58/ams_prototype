"""Run python verify.py with Playwright and Chromium installed. Uses disposable data."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from qa import approve_result, TEST_PASSWORD, initialize, request, http, login, sessions
import shutil
import json, os, sys, subprocess, uuid, sqlite3

ROOT=Path(__file__).resolve().parent
PHASE=json.loads((ROOT/'demo.json').read_text(encoding='utf-8'))['phase']
total=0


def check(value, label):
    global total
    if not value:
        raise AssertionError(label)
    total+=1
    print('PASS',label,flush=True)


@contextmanager
def running(directory, initialize_sessions=True, *, actors=False):
    storage='--actors-dir' if actors else '--data-dir'
    p=subprocess.Popen([sys.executable,'-B',str(ROOT/'app.py'),storage,str(directory),'--port','0'],
                       cwd=ROOT,stdout=subprocess.PIPE,text=True)
    try:
        address=p.stdout.readline().strip()
        check(address.startswith('http://127.0.0.1:'),'Server startup')
        if initialize_sessions and not actors:
            initialize(address)
        yield address
    finally:
        if p.poll() is None:
            p.terminate()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()


def read(url,who,sample='sample'):
    return request(url,dict(actor=who,action='view',dataset=sample))[1]


def support(url,who):
    return request(url,dict(actor=who,action='view',dataset='sample',desk=dict(page='export')))[1]


def message(state,op,**data):
    data['series']=state['series']
    return dict(actor=state['actor'],dataset=state['dataset'],action=op,requestId=uuid.uuid4().hex,
                version=state['version'],data=data)


def write(url,who,op,expected=200,**data):
    body=message(read(url,who),op,**data)
    return request(url,body,expected)[1]


def permissions(url):
    worked=read(url,'R01','example')
    check(len(worked['events'])==11 and len(worked['rows'])==4,'Worked example imports all eleven events')
    check(not read(url,'S01')['rows'],'Empty sample starts independently')
    write(url,'S01','register',409,code='CSE310')
    check(not read(url,'R01')['events'],'Previous pass required')
    write(url,'S02','register',code='CSE310')
    check(len(read(url,'I02')['rows'])==1 and not read(url,'I01')['rows'],'Class assignments')
    write(url,'I01','submit',403,id='S02-CSE310',version=1,mark=75)
    write(url,'S02','submit',403,id='S02-CSE310',version=1,mark=75)
    for bad in [True,None,101,-1,'-4','78.5','']:
        write(url,'I02','submit',400,id='S02-CSE310',version=1,mark=bad)
    check(len(read(url,'R01')['events'])==1,'Invalid and unauthorised entries leave no event')
    write(url,'I02','submit',id='S02-CSE310',version=1,mark=0)
    write(url,'R01','return',400,id='S02-CSE310',version=2,reason=' '*3)
    write(url,'R01','return',400,id='S02-CSE310',version=2,reason='x'*301)
    check(read(url,'S02')['rows'][0]['mark'] is None,'Unpublished zero is hidden')
    write(url,'R01','publish',409,id='S02-CSE310',version=2)
    approve_result(url,'S02-CSE310',2,'H02')
    write(url,'R01','publish',id='S02-CSE310',version=2)
    check(read(url,'S02')['rows'][0]['mark']==0,'Published zero remains zero')
    write(url,'I02','submit',409,id='S02-CSE310',version=3,mark=90)
    prior=message(read(url,'S01'),'register',code='CSE210')
    write(url,'R01','reset')
    request(url,prior,409)
    check(not read(url,'R01')['events'] and read(url,'R01','example')==worked,'Reset isolates samples and invalidates old forms')
    a,b=[message(read(url,k),'register',code='CSE210') for k in ('S01','S02')]
    with ThreadPoolExecutor(2) as pool:
        replies=list(pool.map(lambda x:request(url,x,None)[0],[a,b]))
    check(sorted(replies)==[200,409],'One seat and two concurrent requests')
    accepted=[a,b][replies.index(200)]
    request(url,accepted)
    write(url,accepted['actor'],'register',409,code='CSE210')
    check(len(read(url,'R01')['events'])==1,'Retry and duplicate protection')
    write(url,'R01','reset')


def independent_edits(url):
    sessions['A01']=login(url,'A01')
    """Use separate authenticated sessions, retaining the view each form opened."""
    rid='S01-CSE210'
    ticket=dict(title='Example', severity='S3', message='Demo', release='Test', test='8A',
                environment='Local', steps='Try', expected='Expected', observed='Observed', evidence='Notes')
    write(url,'S01','register',code='CSE210')
    original=read(url,'I01')
    submit=message(original,'submit',id=rid,version=1,mark=78)
    competing=message(original,'submit',id=rid,version=1,mark=89)
    old_reset=message(read(url,'R01'),'reset')
    report=message(read(url,'S02'),'desk.report',**ticket)
    request(url,report)
    case=read(url,'S02')
    comment=message(case,'desk.comment',id=1,version=1,message='Details')
    stale_comment=message(case,'desk.comment',id=1,version=1,message='Earlier draft')
    request(url,submit)
    request(url,comment)
    request(url,competing,409)
    request(url,stale_comment,409)
    request(url,old_reset,409)
    request(url,submit)
    request(url,report)
    current={**read(url,'R01'),**support(url,'A01')}
    check(len(current['events'])==2 and current['rows'][0]['mark']==78 and
          current['rows'][0]['version']==2,'Unrelated ticket permits mark entry and replays add no event')
    check(len(current['cases'])==1 and len(current['cases'][0]['timeline'])==2,
          'Case version rejects competing edits independently of academic changes')
    write(url,'R01','reset')
    write(url,'S01','register',code='CSE210')
    request(url,message(read(url,'S02'),'desk.report',**ticket))
    request(url,competing,409)
    request(url,stale_comment,409)
    request(url,report,409)
    current={**read(url,'R01'),**support(url,'A01')}
    check(len(current['events'])==1 and current['rows'][0]['mark'] is None and
          len(current['cases'])==1 and len(current['cases'][0]['timeline'])==1,
          'Reset invalidates old forms even when record IDs and versions are reused')
    write(url,'R01','reset')


def workflows(browser,url):
    from playwright.sync_api import expect
    contexts={}
    errors=[]
    page=None
    def portal(who):
        nonlocal page
        if who not in contexts:
            ctx=browser.new_context(viewport={'width':1440,'height':960},reduced_motion='reduce')
            current=ctx.new_page()
            current.set_default_timeout(16000)
            current.on('pageerror',lambda e:errors.append(str(e)))
            current.on('response',lambda r:errors.append(str(r.status)+' '+r.url[:120]) if r.status>=400 and not r.url.endswith('/api') else None)
            current.goto(url)
            current.fill('#user-id',who)
            current.fill('#entry-key',TEST_PASSWORD)
            current.click('#submit-login')
            contexts[who]=current
        else:
            current=contexts[who]
            current.reload()
        page=current.frame_locator('#portal')
        page.locator('#main').wait_for()
        expect(page.locator('#main .hero')).to_be_visible(timeout=16000)
        expect(page.locator('.identity-label')).to_contain_text(who)
        return current
    def act(key):
        loc=page.locator('[data-act="'+key+'"]:visible').first
        loc.click()
    def saved():
        expect(page.locator('.saved-notice')).to_be_visible()
    def mark(n):
        page.locator('#mark').fill(str(n))
        page.locator('button[form="mark-form"]').click()
        act('commit')
        saved()
    try:
        portal('S01')
        act('course:CSE210')
        act('commit')
        saved()
        check(len(read(url,'S01')['rows'])==1,'Student reserves the last CSE210 seat in the browser')
        portal('I01')
        act('mark:S01-CSE210')
        mark(78)
        check(read(url,'R01')['rows'][0]['mark']==78,'Instructor submits 78')
        portal('R01')
        act('review:S01-CSE210')
        act('return')
        page.locator('#reason').fill('Please check the laboratory total.')
        page.locator('button[form="return-form"]').click()
        act('commit')
        saved()
        s=read(url,'S01')
        check(s['rows'][0]['mark'] is None and 'reason' not in s['rows'][0] and not s['events'],'No internal feedback or unreleased mark')
        portal('I01')
        act('mark:S01-CSE210')
        mark(82)
        approve_result(url,'S01-CSE210',4)
        portal('R01')
        act('review:S01-CSE210')
        write(url,'R01','publish',409,id='S01-CSE210',version=2)
        check(len(read(url,'R01')['events'])==4,'Stale decision refused without event')
        act('publish')
        act('commit')
        saved()
        portal('S01')
        act('course:CSE210')
        expect(page.locator('#pop')).to_contain_text('82 / 100')
        check(not read(url,'S02')['rows'] and len(read(url,'R01')['events'])==5,'Publication and student isolation')
        for width in [390,768,1440]:
            for person in ('S01','I01','R01'):
                current=portal(person)
                current.set_viewport_size({'width':width,'height':900})
                check(page.locator('html').evaluate('el=>el.scrollWidth <= el.ownerDocument.defaultView.innerWidth + 2'),person+' fits '+str(width)+'px')
        for tab in contexts.values():tab.set_viewport_size({'width':1440,'height':960})
        for who in ('I01','R01','S01'):
            portal(who)
            act('go:support')
            expect(page.locator('#support-page')).to_be_visible()
        page.locator('[data-support=create]').click()
        for k in ('title','message'):
            page.locator('[name='+k+']').fill('Test '+k)
        page.locator('[form=support-form]').click()
        expect(page.locator('#support-page .report-status')).to_contain_text('sent.')
        check(len(support(url,'S01')['cases'])==1,'Report created through student support form')
        check(not errors,'No browser errors or missing assets '+str(errors))
    finally:
        for tab in contexts.values():tab.context.close()


def incidents(url):
    cid=support(url,'S01')['cases'][0]['id']
    check(not support(url,'S02')['cases'] and not support(url,'I01')['cases'],'Reporter isolation')
    write(url,'S01','desk.assign',403,id=cid,version=1,message='No')
    check(not support(url,'R01')['cases'],'Registrar does not have access to other users’ tickets')
    def action(op,who='A01',expected=200,**values):
        state=support(url,who)
        v=state['cases'][0]['version']
        return request(url,message(state,'desk.'+op,id=cid,version=v,message='Public response',**values),expected)
    action('assign',owner='Internal operator',due='2099-01-01T11:30',containment='Pause processing')
    check('Internal operator' not in json.dumps(support(url,'S01')),'Internal evidence remains private')
    for label in ('Fail','Pass'):
        action('cause',method='Review',cause='Test cause',requirement='R1',evidence='Log 1')
        action('correct',change='T1',fix='Test change',prevention='Regression suite')
        action('verify',reviewer='Tester',retest='Original steps',regression='Other roles',evidence='Log 2',result=label)
        if label=='Fail':
            action('close',expected=409)
            check(support(url,'S01')['cases'][0]['status']=='Analysis','Failed retest prevents closure')
    action('close',lesson='Record the case',risk='Monitor',regression='Recheck each term')
    action('reopen',who='S01')
    check(len(support(url,'S01')['cases'][0]['timeline'])==10,'Reopening preserves case history')
    request(url,message(support(url,'A01'),'desk.review',period='Start of term',decision='Checked',owner='Administrator',evidence='Rehearsal'))
    check(len(support(url,'A01')['reviews'])==1 and 'reviews' not in support(url,'I01'),'Operating review scope')


def main():
    from playwright.sync_api import sync_playwright
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        folder=base/'records'
        with running(folder) as url:
            permissions(url)
            independent_edits(url)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
                try:
                    workflows(browser,url)
                finally:
                    browser.close()
            incidents(url)
            before=read(url,'R01')
        with running(folder) as url:
            check(read(url,'R01')==before,'Database persists across restart')
        import maintenance
        bundle=base/'copy'
        restored=base/'restored'
        maintenance.backup(folder,bundle)
        maintenance.restore(bundle,restored)
        with running(restored) as url:
            check(read(url,'R01')==before,'Restore reconciles academic and support records')
        with (bundle/'sample.sqlite3').open('ab') as stream:
            stream.write(b'bad')
        try:
            maintenance.restore(bundle,base/'bad')
        except RuntimeError:
            check(not (base/'bad').exists(),'Damaged backup rejected before restoration')
        else:
            raise AssertionError('Corrupted backup was accepted')
    print('VERIFIED',PHASE,total,flush=True)


if __name__=='__main__':
    main()
