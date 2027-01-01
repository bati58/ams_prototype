"""Phase 12. Use only disposable databases and browser profiles."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal, ROUND_HALF_UP
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import app, assessment, catalogue, maintenance, operations, registration, registry
from qa import http, login, request
from verify import read, write, message, running
from test_registry import save

RID='S01-CSE210'
PARTS=[dict(name='Coursework',maximum=40,weight=40),dict(name='Exam',maximum=100,weight=60)]


def upgrade(folder):
    folder.mkdir()
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        db.executescript(app.DDL+operations.DDL)
        catalogue.migrate(db)
        registry.migrate(db)
        registration.migrate(db)
        app.reset(db,'example')
        old=[tuple(x) for x in db.execute('SELECT * FROM enrolment')]
        assert db.execute('PRAGMA user_version').fetchone()[0]==3
    app.init(folder)
    app.init(folder)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        assert [tuple(x) for x in db.execute('SELECT * FROM enrolment')]==old
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        published=assessment.results(db)
        assert all(x['legacy'] for x in published)
        assert {x['id']:x['mark'] for x in published}=={x[0]:x[5] for x in old if x[3]=='Published'}
        assert len(assessment.department_queue(db,'CSE',app.CONFIG['people']))==len(
            [x for x in old if x[3]=='Submitted' and x[2] in ('CSE210','CSE220')])
    print('PASS Populated v3 migration, preserved releases, repeat startup and pending review')


def boundaries():
    # Independent decimal arithmetic and expected grade cutoffs from the sample policy.
    bands=[(0,'F',0),(40,'D',1),(45,'C−',1.75),(50,'C',2),(60,'C+',2.5),(65,'B−',2.75),
           (70,'B',3),(75,'B+',3.5),(80,'A−',3.75),(85,'A',4),(90,'A+',4)]
    cases=0
    for i,(minimum,letter,points) in enumerate(bands):
        for hundredths in [minimum*100-1,minimum*100,minimum*100+1]:
            if hundredths<0:
                continue
            value=hundredths/100
            total=assessment.calculate(assessment.DEFAULT,[value])[1]
            assert total==value
            assert next(tuple(b) for b in assessment.BANDS if total>=b[0])==bands[i-(value<minimum)]
            cases+=1
    weighted=[dict(name='Lab',maximum=30,weight=35),dict(name='Exam',maximum=80,weight=65)]
    for i in range(101):
        scores=[str(Decimal(i)*Decimal('0.30')),str(Decimal(100-i)*Decimal('0.8'))]
        expected=(Decimal(scores[0])*35/30+Decimal(scores[1])*65/80).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
        assert Decimal(str(assessment.calculate(weighted,scores)[1]))==expected
    assert assessment.calculate([dict(name='Exam',weight=100,maximum=200)],['159.99'])[1]==80
    print('PASS',cases,'grade boundaries, 101 weighted totals and an exact half-up rounding case')


def workflows(url):
    head,other=login(url,'H01'),login(url,'H02')
    def queue(session):
        return http(url,'/department',dict(action='view'),session)[1]
    series=queue(head)['series']
    def decide(v,decision='Approved',status=200,who=head,rid=RID):
        return http(url,'/department',dict(action='result',series=series,id=rid,version=v,
                    decision=decision,reason='Checked component evidence'),who,status)[0]
    def release(v,status=200,rid=RID):
        return write(url,'R01','publish',status,id=rid,version=v)
    def enter(v,scores,op='submit',status=200,who='I01',**extra):
        fields=dict(id=RID,version=v,scores=scores,scale=1,revision=1)
        return write(url,who,op,status,**{**fields,**extra})
    def grades():
        return read(url,'S01')['assessment']['gpa']
    def setup(parts,status=200,who='I01',revision=0):
        return write(url,who,'components',status,offering='CSE210',revision=revision,components=parts)

    write(url,'S01','register',code='CSE210')
    initial=read(url,'R01')
    for actor in ('I02','R01','S01'):
        setup(PARTS,403,actor)
    for bad in ([],[PARTS[0]],[PARTS[0],dict(PARTS[1],weight=61)],
                [dict(PARTS[0],maximum=0),PARTS[1]],[dict(PARTS[0],name='exam'),PARTS[1]]):
        setup(bad,400)
    assert read(url,'R01')==initial
    setup(PARTS)
    setup(PARTS,409)
    enter(1,[23,70],who='I02',status=403)
    enter(1,[23,70],revision=0,status=409)
    enter(1,[23,70],scale=2,status=409)
    for bad in ([],[0],[-1,0],[41,0],[False,0],[0,100.01],[None,0],[0,'4.123'],[0,0,40]):
        enter(1,bad,status=400)
    write(url,'I01','submit',400,id=RID,version=1,mark=100)
    assert read(url,'I01')['rows'][0]['version']==1
    body=message(read(url,'I01'),'submit',id=RID,version=1,revision=1,scale=1,scores=[30,'74.99'])
    result=request(url,body)[1]
    assert request(url,body)[1]==result
    assert result['rows'][0]['mark']==74.99 and result['rows'][0]['submissions'][0]['grade']=='B'
    setup(PARTS,409,revision=1)
    assert not queue(other)['results']
    decide(2,status=403,who=other)
    decide(2,status=403,who=login(url,'A01'))
    release(2,409)
    assert not read(url,'S01')['registry']['results'] and not read(url,'S02')['registry']['results']
    decide(2,'Returned')
    enter(3,[30,75])
    decide(2,status=409)
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _:decide(4,status=None),range(2)))==[200,409]
    write(url,'R01','return',id=RID,version=4,reason='Recheck the coursework')
    enter(5,[31,75])
    release(4,409)
    release(6,409)
    decide(6)
    assert read(url,'S01')['rows'][0]['mark'] is None
    release(6)
    release(6,409)
    assert grades()['cumulative']==dict(gpa=3.5,credits=3,quality=10.5)
    print('PASS Assignment, component validation, retry, concurrent review, stale approval and student isolation')

    original=read(url,'S01')
    enter(7,[40,90],status=409)
    enter(7,[40,90],'amend',400)
    enter(7,[31,75],'amend',400,reason='No change')
    enter(7,[40,90],'amend',403,who='I02',reason='Wrong class')
    enter(7,[40,90],'amend',reason='Exam script recounted')
    release(8,409)
    decide(8,'Returned')
    enter(9,[38,90],reason='Second review of exam script')
    decide(10)
    for field in ('registry','rows','assessment'):
        assert read(url,'S01')[field]==original[field]
    final=release(10)['rows'][0]
    assert final['mark']==92 and final['version']==11
    history=final['submissions']
    assert [s['total'] for s in history]==[92,94,76,75,74.99]
    assert history[0]['amendment']=='Second review of exam script'
    assert [x['actor'] for x in history[0]['decisions']]==['H01','R01']
    assert all(x['decided'] and x['note'] for x in history[0]['decisions'])
    assert 'recounted' not in json.dumps(read(url,'S01'))
    assert grades()['cumulative']['gpa']==4
    print('PASS Original release retained while amendment returned, revised and reapproved with complete history')

    save(url,'course',id='CSE220',name='Computer Networks',programme='CSE',credits=4,edit=True)
    write(url,'S01','register',code='CSE220')
    write(url,'I01','submit',id='S01-CSE220',version=1,mark=0)
    decide(2,rid='S01-CSE220')
    release(2,rid='S01-CSE220')
    assert grades()['cumulative']['gpa']==1.71
    save(url,'term',id='T2',name='Second term',year='2027',start='2020-01-01',end='2099-12-31',
         opens='2020-01-01',closes='2099-11-30',edit=False)
    save(url,'section',id='T2-A',name='A',term='T2',edit=False)
    save(url,'offering',id='NEXT',code='CSE210',section='T2-A',instructor='I01',capacity=20,published=True,edit=False)
    save(url,'activate',id='T2')
    scale=[[85,'High',4],[50,'Pass',3],[0,'Fail',0]]
    def grading(v,repeat,bands=scale,status=200,who='R01'):
        return write(url,who,'grading',status,version=v,repeats=repeat,bands=bands)
    grading(1,'all',status=403,who='I01')
    grading(1,'all',scale[:-1],400)
    grading(1,'all',scale[::-1],400)
    grading(1,'all')
    grading(1,'best',status=409)
    write(url,'S01','register',code='CSE210')
    write(url,'I01','submit',id='S01-NEXT',version=1,mark=50,scale=2)
    decide(2,rid='S01-NEXT')
    release(2,rid='S01-NEXT')
    results=read(url,'S01')['registry']['results']
    assert [(x['grade'],x['scale']) for x in results]==[('A+',1),('F',1),('Pass',2)]
    assert [x['gpa'] for x in grades()['semesters']]==[1.71,3]
    assert grades()['cumulative']==dict(gpa=2.1,quality=21,credits=10)
    grading(2,'latest')
    assert grades()['cumulative']==dict(gpa=1.29,quality=9,credits=7)
    grading(3,'best')
    assert grades()['cumulative']==dict(gpa=1.71,quality=12,credits=7)
    assert read(url,'S01')['registry']['results']==results
    save(url,'activate',id='T1')
    enter(11,[39,90],'amend',status=409,scale=4,reason='Review old scale')
    enter(11,[39,90],'amend',reason='Review old scale')
    decide(12)
    assert read(url,'S01')['rows'][0]['mark']==92
    print('PASS Versioned scales, zero-point failure, preserved grade, semester and cumulative GPAs for all repeat rules')


def browser_flow(url,out=None):
    from playwright.sync_api import sync_playwright,expect
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        def sign(actor):
            p=browser.new_page(viewport={'width':1320,'height':870},reduced_motion='reduce')
            p.set_default_timeout(20000)
            p.on('pageerror',lambda err:errors.append(str(err)[:200]))
            p.goto(url)
            p.click('#login-shortcuts summary')
            if out:
                p.click('#appearance')
            p.click('[data-login-id='+actor+']')
            f=p.frame_locator('#portal')
            f.locator('.hero').wait_for()
            return p,f
        def click(f,action):
            f.locator('[data-act="'+action+'"]:visible').first.click()
        def save_form(f):
            expect(f.locator('main #registry-form')).to_be_visible()
            expect(f.locator('dialog[open]')).to_have_count(0)
            f.locator('#reg-save').click()
            f.locator('main:not(:has(#registry-form)), #error:not(:empty)').first.wait_for()
            assert not f.locator('#registry-form').count(),f.locator('#error').inner_text()
        def fits(p,f):
            for width in (320,390,768,1024,1320):
                p.set_viewport_size({'width':width,'height':820})
                assert f.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),width
        def preview(p,name):
            if out:
                p.set_viewport_size(dict(width=1360,height=960))
                p.mouse.move(0,0)
                p.frame_locator('#portal').locator('html').evaluate('e=>e.ownerDocument.defaultView.scrollTo(0,0)')
                p.frame_locator('#portal').locator('#messages').filter(has_text='Changes saved').wait_for(state='hidden')
                p.wait_for_timeout(200)
                p.screenshot(path=out/(name+'.png'))
        def commit(f):
            click(f,'commit')
            f.locator('.saved-notice, #error:not(:empty)').first.wait_for()
            assert f.locator('.saved-notice').is_visible(),(errors,f.locator('#error').inner_text())
        def reload(p,f):
            # An open review changes the heading. Only its owning module should return.
            module=f.locator('header strong').get_attribute('data-module')
            p.reload()
            expect(f.locator('header strong')).to_have_text(module)
            expect(f.locator('#pop')).to_be_hidden()
            click(f,'go:dashboard')
            f.locator('.hero').wait_for()
        def head_review(hp,h,decision,note):
            reload(hp,h)
            click(h,'go:approvals')
            fits(hp,h)
            click(h,'result:'+RID)
            h.locator('#result-decision').select_option(decision)
            h.locator('#result-note').fill(note)
            fits(hp,h)
            if decision=='Approved':
                preview(hp,'Result-approval')
            h.locator('#save').click()
            expect(h.locator('#editor')).to_be_hidden()
        def release():
            reload(rp,r)
            click(r,'go:review')
            click(r,'review:'+RID)
            fits(rp,r)
            click(r,'publish')
            commit(r)
        rp,r=sign('R01')
        click(r,'go:grading')
        fits(rp,r)
        preview(rp,'Grading-policy')
        click(r,'grade-edit')
        r.locator('[name=repeats]').select_option('latest')
        fits(rp,r)
        save_form(r)
        expect(r.locator('main')).to_contain_text('Scale v2')
        sp,s=sign('S01')
        click(s,'course:CSE210')
        commit(s)
        ip,i=sign('I01')
        click(i,'go:assessments')
        fits(ip,i)
        click(i,'components:CSE210')
        click(i,'sample-parts')
        click(i,'add-part')
        click(i,'remove-part:2')
        fits(ip,i)
        preview(ip,'Components')
        save_form(i)
        expect(i.locator('main')).to_contain_text('Final exam')
        click(i,'go:marks')
        click(i,'mark:'+RID)
        scores=i.locator('[name=score]')
        scores.nth(0).fill('32')
        scores.nth(1).fill('75')
        expect(i.locator('#score-total')).to_contain_text('77 / 100')
        fits(ip,i)
        preview(ip,'Score-entry')
        i.locator('[form=score-form]').click()
        click(i,'edit')
        expect(scores.nth(1)).to_have_value('75')
        i.locator('[form=score-form]').click()
        commit(i)
        reload(rp,r)
        click(r,'review:'+RID)
        expect(r.locator('[data-act=publish]')).to_have_count(0)
        hp,h=sign('H01')
        head_review(hp,h,'Returned','Please double-check the exam')
        reload(ip,i)
        click(i,'go:returned')
        click(i,'mark:'+RID)
        expect(scores.nth(0)).to_have_value('32')
        expect(i.locator('#pop')).to_contain_text('double-check')
        scores.nth(1).fill('80')
        i.locator('[form=score-form]').click()
        commit(i)
        head_review(hp,h,'Approved','Confirmed the exam correction')
        release()
        reload(ip,i)
        click(i,'go:assessments')
        click(i,'amend:'+RID)
        scores.nth(0).fill('38')
        i.locator('#amendment').fill('Verified additional laboratory credit')
        fits(ip,i)
        i.locator('[form=score-form]').click()
        commit(i)
        reload(sp,s)
        click(s,'go:gpa')
        expect(s.locator('main')).to_contain_text('80 / 100')
        expect(s.locator('main')).not_to_contain_text('86 / 100')
        head_review(hp,h,'Approved','Checked additional laboratory credit')
        release()
        click(r,'go:published')
        click(r,'record:'+RID)
        expect(r.locator('#pop')).to_contain_text('80 / 100')
        expect(r.locator('#pop')).to_contain_text('86 / 100')
        fits(rp,r)
        preview(rp,'Amendment-history')
        reload(sp,s)
        click(s,'go:gpa')
        expect(s.locator('.gpa-stats')).to_contain_text('4.00')
        expect(s.locator('main')).to_contain_text('86 / 100')
        fits(sp,s)
        preview(sp,'Student-GPA')
        click(s,'go:results')
        click(s,'course:CSE210')
        expect(s.locator('#pop')).to_contain_text('38 / 40')
        expect(s.locator('#pop')).not_to_contain_text('Verified additional')
        assert not errors,errors
        browser.close()
    print('PASS Chromium grading policy, component editing, correction, two approvals, amendment and GPA at 320–1320 px')


def main():
    boundaries()
    with TemporaryDirectory() as temp:
        base=Path(temp)
        upgrade(base/'upgrade')
        with running(base/'server') as url:
            workflows(url)
            before=read(url,'R01')
        maintenance.backup(base/'server',base/'backup')
        maintenance.restore(base/'backup',base/'copy')
        with running(base/'copy') as url:
            assert read(url,'R01')==before
            write(url,'R01','publish',id=RID,version=12)
            assert read(url,'S01')['rows'][0]['mark']==93
            stale=dict(action='result',series=before['series'],id=RID,version=12,decision='Approved',reason='Stale')
            write(url,'R01','reset')
            http(url,'/department',stale,login(url,'H01'),409)
            assert not read(url,'S01')['registry']['results']
        print('PASS Restored pending approval, amendment history, publication and stale reset refusal')
        with running(base/'browser',actors=True) as url:
            browser_flow(url)


if __name__=='__main__':
    main()
