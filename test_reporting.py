"""Phase 13 acceptance checks. Only disposable servers, browser profiles and test mail."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import csv
from datetime import date, timedelta
from email import policy as mailpolicy
from email.parser import BytesParser
import io
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

import app, notices, registry, reporting
from qa import approve_result, http, login, request, sessions
from test_registration import policy, decision
from test_registry import save
from verify import read, write, message, running


def download(url,who,path,body,mime):
    cookie,token=sessions[who]
    headers={'Cookie':cookie,'X-AMS-CSRF':token,'Content-Type':'application/json','X-AMS-Client':'portal'}
    with urlopen(Request(url+path,json.dumps(body).encode(),headers),timeout=30) as response:
        assert response.headers.get_content_type()==mime
        assert 'attachment' in response.headers['Content-Disposition'] and response.headers['Cache-Control']=='no-store'
        return response.read()


def report(url,who,kind='performance',status=200,**extra):
    return http(url,'/reports',dict(kind=kind,**extra),sessions[who],status)[1]


def box(url,who,status=200,**extra):
    return http(url,'/inbox',extra,sessions[who],status)[1]


def signup_staff(url):
    for actor in ('H01','H02','A01'):
        sessions[actor]=login(url,actor)


def release(url,sid,course,mark,head='H01',tutor='I01'):
    rid=sid+'-'+course
    write(url,sid,'register',code=course)
    write(url,tutor,'submit',id=rid,version=1,mark=mark)
    http(url,'/department',dict(action='result',series=read(url,sid)['series'],id=rid,version=2,
         decision='Approved',reason='Checked scores'),sessions[head])
    body=message(read(url,'R01'),'publish',id=rid,version=2)
    request(url,body)
    request(url,body)


def workflows(url,folder):
    signup_staff(url)
    for endpoint in ('/inbox','/reports'):
        http(url,endpoint,{},None,401)
        http(url,endpoint,{},(sessions['S01'][0],'wrong'),403)
        http(url,endpoint,dict(dataset='example'),sessions['R01'],403)
    for who in ('A01','R01','I01','H01'):
        report(url,who,'transcript',403,format='pdf')
    for who in ('S01','A01'):
        report(url,who,'enrolment',403,format='csv')
    report(url,'S02','transcript',403,student='S01')
    report(url,'H02',status=403,department='CSE')
    report(url,'I02',status=403,instructor='I01')
    report(url,'R01',status=400,term='missing')
    assert report(url,'R01')['totals']['rate'] is None
    release(url,'S01','CSE210',84)
    release(url,'S01','CSE220',0)
    release(url,'S02','CSE310',66,'H02','I02')
    write(url,'S02','register',code='CSE220')
    write(url,'I01','submit',id='S02-CSE220',version=1,mark=92)
    for who in ('H01','I01'):
        data=report(url,who)
        assert {r['department'] for r in data['items']}=={'CSE'}
        assert data['totals']['average']==42 and data['totals']['rate']==50
        assert 'S01' not in json.dumps(data) and 'S02' not in json.dumps(data)
    for who in ('H02','I02'):
        data=report(url,who)
        assert [r['code'] for r in data['items']]==['CSE310'] and data['totals']['rate']==100
    t=report(url,'R01')['totals']
    assert (t['enrolled'],t['released'],t['pending'],t['passed'],t['failed'])==(4,3,1,2,1)
    assert t['rate']==66.67 and t['average']==50 and t['available']==2
    assert [r['mark'] for r in report(url,'S02','transcript')['items']]==[66]
    write(url,'I01','amend',id='S01-CSE220',version=3,mark=90,reason='Check recorded score')
    transcript=report(url,'S01','transcript')
    assert sorted(r['mark'] for r in transcript['items'])==[0,84]
    assert transcript['gpa']==read(url,'S01')['assessment']['gpa']
    assert report(url,'R01')['totals']==t
    assert reporting.safe_cell(' =1+1')=="' =1+1"
    for who,kind in [('S01','transcript'),('H01','enrolment'),('I01','performance'),('R01','performance')]:
        data=download(url,who,'/reports',dict(kind=kind,format='pdf'),'application/pdf')
        assert data.startswith(b'%PDF') and b'%%EOF' in data[-16:]
        if kind=='transcript':
            continue
        data=download(url,who,'/reports',dict(kind=kind,format='csv'),'text/csv')
        rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        assert rows[-1]['Department']=='Total' and rows[-1]['Enrolled']==('4' if who=='R01' else '3')
        assert who=='R01' or b'CSE310' not in data
        if who=='R01':
            assert rows[-1]['Pass rate (%)']=='66.67'
    print('PASS Restricted PDF and CSV, failure, weighted totals, withheld mark and pending amendment')

    assert box(url,'S01')['unread']==2 and box(url,'S02')['unread']==1
    assert box(url,'H01')['unread']==4 and box(url,'H02')['unread']==1
    assert box(url,'R01')['unread']==3 and box(url,'I01')['unread']==2
    write(url,'R01','return',id='S01-CSE220',version=4,reason='Private note')
    returned=box(url,'I01')['items'][0]
    assert returned['category']=='Decision' and 'Private note' not in returned['body']
    write(url,'I01','submit',id='S01-CSE220',version=5,mark=90,reason='Checked')
    approve_result(url,'S01-CSE220',6)
    write(url,'R01','publish',id='S01-CSE220',version=6)
    assert report(url,'R01')['totals']['rate']==100
    first=box(url,'S01')['items'][0]
    assert first['title']=='Amended result published' and first['delivered']
    key=first['id']
    for who in ('S02','R01','A01'):
        for action in ('email','read'):
            box(url,who,403,action=action,id=key)
    box(url,'S01',403,recipient='S02')
    raw=download(url,'S01','/inbox',dict(action='email',id=key),'message/rfc822')
    mail=BytesParser(policy=mailpolicy.default).parsebytes(raw)
    assert first['title'] in mail['Subject'] and first['body'] in mail.get_content()
    assert mail['To'] and mail['Message-ID'] and '90' not in mail.get_content()
    for _ in range(2):
        assert box(url,'S01',action='read',id=key)['unread']==2
    assert box(url,'S01',action='readAll',through=key)['unread']==0
    assert read(url,'S01')['unread']==0 and read(url,'S02')['unread']==1
    write(url,'S01','registry.request',field='year',proposed=3,reason='Transferred')
    save(url,'review',id=1,decision='Approved',response='Checked')
    assert box(url,'S01')['items'][0]['title']=='Correction approved'
    assert box(url,'R01')['items'][0]['title']=='New correction request'
    save(url,'term',id='T2',name='Second term',year='2027',start='2020-01-01',end='2099-12-31',
         opens='2020-01-01',closes='2099-11-30',edit=False)
    save(url,'section',id='T2-A',name='=A',term='T2',edit=False)
    save(url,'offering',id='NEXT',code='CSE210',section='T2-A',instructor='I01',capacity=20,published=True,edit=False)
    save(url,'activate',id='T2')
    assert report(url,'H01')['totals']['released']==0
    assert report(url,'H01',term='T1')['totals']['released']==2
    assert not report(url,'H02',term='T2')['items']
    assert len(report(url,'S01','transcript')['items'])==2
    csv_data=download(url,'H01','/reports',dict(kind='enrolment',format='csv'),'text/csv')
    assert next(csv.DictReader(io.StringIO(csv_data.decode('utf-8-sig'))))['Section']=="'=A"
    print('PASS Historical term selection, isolation after term change and spreadsheet-safe text')
    print('PASS Exactly scoped reviews, decisions and releases, private email and read state')
    write(url,'R01','reset')
    assert not box(url,'S01')['items'] and box(url,'A01')['total']==0
    policy(url,approval=True)
    plan=write(url,'S01','register',code='CSE210')['schedule']['plans'][0]['id']
    totals=report(url,'I01','enrolment')['totals']
    assert totals['reserved']==1 and totals['available']==3 and not totals['enrolled']
    assert box(url,'H01')['unread']==1 and not box(url,'H02')['items']
    decision(url,sessions['H01'],plan,False)
    decision(url,sessions['H01'],plan,False,409)
    assert report(url,'I01','enrolment')['totals']['available']==4
    # Race the first delivery of the decision against additional retry requests.
    def retry(_):
        return box(url,'A01',action='retry')
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(retry,range(8)))
    assert [n['category'] for n in box(url,'S01')['items']]==['Decision','Deadline']
    assert [n['category'] for n in box(url,'S02')['items']]==['Deadline']
    assert all(r['total']==r['delivered']==4 and r['pending']==0 and 'items' not in r for r in results)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        assert db.execute('SELECT count(DISTINCT message) FROM test_mail').fetchone()[0]==4
    print('PASS Pending seats, denial and concurrent delivery retries leave one email per event and recipient')


def upgrade(folder):
    app.init(folder)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        db.executescript('DROP TABLE test_mail; DROP TABLE notice; PRAGMA user_version=4;')
        series=db.execute('SELECT series FROM meta').fetchone()[0]
    app.init(folder)
    app.init(folder)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        assert db.execute('SELECT series FROM meta').fetchone()[0]==series
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        due=date.fromisoformat(registry.today())+timedelta(days=8)
        db.execute("INSERT INTO term_dates VALUES('T1','2027',?,?,?,?)",
                   (registry.today(),due.isoformat(),registry.today(),due.isoformat()))
        assert db.execute('SELECT changes()').fetchone()[0]==1
    for offset,expected in [(4,0),(3,2),(1,2),(0,2),(-1,2)]:
        notices.job(folder,app.CONFIG['people'],(due-timedelta(days=offset)).isoformat())
        with closing(app.open_db(folder/'sample.sqlite3')) as db:
            assert db.execute('SELECT count(*) FROM test_mail').fetchone()[0]==expected
    print('PASS Repeated v4 migration and scheduled reminder window including due date')


def browser_flow(url,out=None):
    from playwright.sync_api import sync_playwright,expect
    from test_actors import choose
    sessions.clear()
    for actor in ('S01','I01','R01','H01'):
        sessions[actor]=choose(url,actor)
    release(url,'S01','CSE210',84)
    release(url,'S01','CSE220',35)
    policy(url)
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        def sign(who):
            p=browser.new_page(viewport=dict(width=1360,height=960),reduced_motion='reduce')
            p.set_default_timeout(15000)
            p.on('pageerror',lambda exc:errors.append(str(exc)[:200]))
            p.goto(url)
            p.click('#login-shortcuts summary')
            if out:
                p.click('#appearance')
            p.click('[data-login-id='+who+']')
            f=p.frame_locator('#portal')
            f.locator('.hero').wait_for()
            return p,f
        def go(name):
            f.locator('#side [data-act="go:'+name+'"]').click()
            f.locator('#report-page .panel').first.wait_for()
            expect(f.locator('dialog[open]')).to_have_count(0)
        def control(cmd):
            return f.locator('[data-report="'+cmd+'"]')
        def download_file(cmd,suffix):
            with p.expect_download() as info:
                control(cmd).click()
            file=info.value
            assert file.suggested_filename.endswith(suffix)
            raw=file.path().read_bytes()
            if suffix=='.pdf':
                assert raw.startswith(b'%PDF')
            if out:
                file.save_as(out/file.suggested_filename)
            return raw
        def check_inbox():
            inbox=f.locator('#report-page')
            expect(inbox.locator('h1')).to_have_text('Inbox')
            expect(inbox.locator('[data-report^="email-"],[data-report="retry"]')).to_have_count(0)
            for text in ('Test email','Email queued','.eml'):
                expect(inbox).not_to_contain_text(text)
        def fits(name=None):
            for width in (320,390,768,1024,1360):
                p.set_viewport_size(dict(width=width,height=960))
                assert f.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(name,width)
                assert f.locator('.report-scroll').evaluate_all(
                    'tables=>tables.every(t=>t.scrollWidth<=t.clientWidth+1)'),(name,width)
                if width<=390:
                    assert f.locator('.report-scroll td:not(:empty)').evaluate_all(
                        'cells=>cells.every(td=>td.querySelector(".report-label").offsetWidth>0)'),(name,width)
                if name and out and width in (390,1360):
                    p.mouse.move(0,0)
                    p.wait_for_timeout(120)
                    p.screenshot(path=out/(name+('-phone' if width==390 else '')+'.png'))
        p,f=sign('S01')
        go('transcript')
        expect(f.locator('#report-page tbody tr')).to_have_count(2)
        expect(f.locator('#report-page')).to_contain_text('Cumulative GPA')
        fits('Transcript')
        download_file('pdf','.pdf')
        # Check the populated menu while rotating the phone. Its last action
        # must stay entirely above quick navigation, including the tap target.
        p.set_viewport_size(dict(width=320,height=568))
        f.locator('#notification-toggle').click()
        f.locator('.notification-list article').first.wait_for()
        all_notices=f.locator('#notifications .notification-all')
        for width,height in ((320,568),(568,320)):
            p.set_viewport_size(dict(width=width,height=height))
            box=all_notices.bounding_box()
            assert box['y']+box['height']<=f.locator('.dock').bounding_box()['y'],(width,box)
        all_notices.click()
        expect(f.locator('.report-message.is-new')).to_have_count(3)
        fits('Inbox')
        check_inbox()
        f.locator('[data-report^="read-"]').first.click()
        expect(f.locator('.report-message.is-new')).to_have_count(2)
        control('readAll').click()
        expect(f.locator('.report-message.is-new')).to_have_count(0)
        expect(f.locator('.report-message .report-tools')).to_have_count(0)
        expect(f.locator('#notification-toggle .notification-count')).to_have_count(0)
        expect(f.locator('#side [data-act="go:inbox"] .nav-count')).to_have_count(0)
        p.close()
        for who,count in [('I01',2),('H01',2),('R01',3)]:
            p,f=sign(who)
            go('inbox')
            expect(f.locator('.report-message')).to_have_count(2)
            check_inbox()
            go('reports')
            expect(f.locator('#report-page tbody tr')).to_have_count(count)
            fits()
            if who=='H01':
                assert b'CSE310' not in download_file('csv','.csv')
                download_file('pdf','.pdf')
            control('performance').click()
            expect(f.locator('#report-page tfoot')).to_contain_text('50%')
            fits('Performance' if who=='R01' else None)
            if who=='R01':
                assert b'CSE310' in download_file('csv','.csv')
                download_file('pdf','.pdf')
            p.close()
        p,f=sign('A01')
        expect(f.locator('#side nav [data-act]')).to_have_text(['Dashboard','Accounts','Activity log'])
        f.locator('header [data-act=find]').click()
        expect(f.locator('#found [data-act="go:inbox"]')).to_be_visible()
        expect(f.locator('#found')).not_to_contain_text('Test email')
        f.locator('#jump-query').press('Escape')
        f.locator('#notification-toggle').click()
        f.locator('.notification-all').click()
        expect(f.locator('#report-page .panel')).to_be_visible()
        check_inbox()
        expect(f.locator('#report-page')).not_to_contain_text('S01')
        fits()
        browser.close()
    assert not errors,errors
    print('PASS Five role Inboxes without email controls, PDF and CSV exports, unread counts and 320–1360 px pages')


def main():
    import maintenance
    with TemporaryDirectory() as temp:
        base=Path(temp)
        upgrade(base/'migration')
        with running(base/'api') as url:
            workflows(url,base/'api')
        maintenance.backup(base/'api',base/'backup')
        maintenance.restore(base/'backup',base/'restored')
        with running(base/'restored') as url:
            signup_staff(url)
            assert box(url,'A01',action='retry')['delivered']==4
            assert box(url,'S01')['unread']==2
        print('PASS Restoring and retrying retains one delivery per notice')
        with running(base/'browser',actors=True) as url:
            browser_flow(url)


if __name__=='__main__':
    main()
