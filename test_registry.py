"""Phase 10, exercised in disposable authenticated workspaces."""
import os
from contextlib import closing
import app
import catalogue
import operations
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import maintenance
from qa import approve_result, http, login, request, TEST_PASSWORD
from verify import running, read, message, write


def save(url,op,expected=200,**data):
    state=read(url,'R01')
    return request(url,message(state,'registry.'+op,revision=state['registry']['version'],**data),expected)[1]


def upgrade_v1(folder):
    folder.mkdir()
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        db.executescript(app.DDL+operations.DDL)
        catalogue.migrate(db)
        app.reset(db,'example')
        assert db.execute('PRAGMA user_version').fetchone()[0]==1
        records=db.execute('SELECT * FROM enrolment ORDER BY id').fetchall()
    app.init(folder)
    app.init(folder)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        assert db.execute('SELECT * FROM enrolment ORDER BY id').fetchall()==records
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
    print('PASS Phase 9 upgrade and repeated startup keep the original enrolments')


def boundaries(url):
    for who in ('S01','I01'):
        write(url,who,'registry.department',403,edit=False,id='BIO',name='Biology')
    write(url,'S01','registry.request',403,id='S02',field='year',proposed=3,reason='Other student')
    assert 'registry' not in read(url,'I01')
    assert 'changes' not in read(url,'S01')['registry']
    assert 'registry' not in read(url,'R01','example')
    first=read(url,'R01')
    save(url,'department',id='EEE',name='Electrical Engineering',edit=False)
    request(url,message(first,'registry.department',id='ELE',edit=False,name='Duplicate',revision=0),409)
    admin=login(url,'A01')
    assert 'EEE' in http(url,'/admin',{'action':'view'},admin)[1]['departments']
    save(url,'programme',id='EE',name='Electronics',department='EEE',edit=False)
    save(url,'course',id='EE101',name='Circuits',programme='EE',credits=4,edit=False)
    save(url,'course',400,id='EE101',name='Circuits',programme='EE',credits=4,prerequisite='EE101',edit=True)
    save(url,'offering',400,id='WRONG',code='EE101',section='T1-A',capacity=20,instructor='I01',published=True,edit=False)
    save(url,'term',400,id='TERM',name='Bad dates',year='2027',start='2027-01-01',end='2027-02-01',
         opens='2027-01-15',closes='2027-01-01',edit=False)
    save(url,'term',id='CLOSED',name='Past',year='2002',start='2002-01-01',end='2002-02-01',
         opens='2002-01-01',closes='2002-01-20',edit=False)
    save(url,'section',id='PA',term='CLOSED',name='A',edit=False)
    save(url,'offering',id='PA-210',code='CSE210',section='PA',capacity=25,instructor='I01',published=True,edit=False)
    save(url,'activate',id='CLOSED')
    assert read(url,'S01')['offerings'][0]['status']=='Closed'
    write(url,'S01','register',409,offering='PA-210',code='CSE210')
    save(url,'activate',id='T1')
    print('PASS Role boundaries, dynamic departments, stale setup edits, cycles, assignments and registration dates')
    save(url,'section',id='T1-B',term='T1',name='B',edit=False)
    save(url,'offering',id='B-210',code='CSE210',section='T1-B',capacity=20,instructor='I01',published=True,edit=False)
    write(url,'S01','register',403,code='CSE210')
    write(url,'S01','register',offering='B-210',code='CSE210')
    write(url,'S01','register',409,offering='CSE210',code='CSE210')
    write(url,'I01','submit',id='S01-B-210',version=1,mark=83)
    approve_result(url,'S01-B-210',2)
    write(url,'R01','publish',id='S01-B-210',version=2)
    save(url,'course',409,id='CSE210',name='Changed',programme='CSE',credits=3,edit=True)
    save(url,'activate',id='CLOSED')
    assert read(url,'S01')['registry']['results'][0]['mark']==83
    assert not read(url,'S02')['registry']['results']
    assert not read(url,'S01')['rows']
    save(url,'activate',id='T1')
    assert read(url,'S01')['rows'][0]['mark']==83
    print('PASS Section identity, duplicate blocking, historical marks and student isolation')
    state=read(url,'R01')
    csv='id,name,programme,year,status,phone\nT01,Abel Taye,CSE,2,Active,\nT01,Alem Alemu,CSE,2,Active,\n'
    body=message(state,'registry.import',revision=state['registry']['version'],csv=csv)
    for _ in range(2):
        report=request(url,body)[1]['registry']['imported']
        assert report['accepted']==1 and report['errors'][0]['row']==3
    save(url,'import',400,csv='id,name\n')
    mixed=save(url,'import',csv='id,name,programme,year,status,phone\n'
               'T02,Mulu Taye,CSE,1,Active,\nT03,"Student\nT04,Hana Taye,CSE,1,Active,\n')
    assert mixed['registry']['imported']['accepted']==2
    assert mixed['registry']['imported']['errors'][0]['row']==3
    write(url,'S01','registry.request',field='year',proposed=3,reason='Transferred credits')
    write(url,'S01','registry.request',409,field='year',proposed=3,reason='Pending')
    save(url,'student',id='S01',name='Hana Bekele',year=2,status='Active',programme='CSE',phone='',edit=True)
    save(url,'review',409,id=1,decision='Approved',response='Reviewed')
    save(url,'review',id=1,decision='Rejected',response='Already amended')
    save(url,'review',409,id=1,decision='Approved',response='Reviewed')
    assert read(url,'S01')['registry']['students'][0]['year']==2
    assert not read(url,'S02')['registry']['corrections']
    assert read(url,'S01')['registry']['corrections'][0]['status']=='Rejected'
    print('PASS Import replay and validation, competing corrections and one-time decisions')


def browser_flow(url):
    from playwright.sync_api import sync_playwright,expect
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        def sign(actor):
            p=browser.new_page(viewport={'width':1320,'height':870},reduced_motion='reduce')
            p.set_default_timeout(10000)
            p.on('pageerror',lambda err:errors.append(str(err)[:200]))
            p.goto(url)
            p.fill('#user-id',actor)
            p.fill('#entry-key',TEST_PASSWORD)
            p.click('#submit-login')
            f=p.frame_locator('#portal')
            f.locator('.hero').wait_for()
            return p,f
        def click(f,action):
            f.locator('[data-act="'+action+'"]:visible').first.click()
        def refresh(p,f):
            f.locator('header [data-act=refresh]').click()
            f.locator('#module-view h1').first.wait_for()
        def fill(f,**values):
            for key,value in values.items():
                field=f.locator('#registry-form [name="'+key+'"]')
                if field.evaluate('e=>e.tagName')=='SELECT':
                    field.select_option(str(value))
                else:
                    field.fill(str(value))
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
        rp,r=sign('R01')
        click(r,'go:setup')
        def create(key,**values):
            click(r,'go:setup:'+key)
            click(r,'registry:'+key)
            fill(r,**values)
            fits(rp,r)
            save_form(r)
            fits(rp,r)
        create('department',id='BUS',name='Business')
        create('programme',id='CS',department='CSE',name='Computing')
        create('course',id='CS401',name='Systems & Interfaces',credits=4,programme='CS')
        create('term',id='T2',name='Second term',year='2027/28',start='2020-01-01',end='2099-12-31',
               opens='2020-01-01',closes='2099-11-30')
        create('section',id='T2-X',name='X',term='T2')
        create('offering',id='T2-X-CS401',code='CS401',section='T2-X',instructor='I01',capacity=60,published=0)
        click(r,'go:setup:term')
        click(r,'registry:activate:T2')
        save_form(r)
        assert not read(url,'I01')['offerings']
        assert not read(url,'S01')['offerings']
        click(r,'go:setup:offering')
        click(r,'registry:publish:T2-X-CS401')
        save_form(r)
        assert not read(url,'I02')['offerings']
        assert len(http(url,'/department',{'action':'view'},login(url,'H01'))[1]['offerings'])==1
        sp,s=sign('S01')
        click(s,'go:courses')
        click(s,'course:T2-X-CS401')
        expect(s.locator('#pop')).to_contain_text('Systems & Interfaces')
        click(s,'commit')
        s.locator('.saved-notice').wait_for()
        ip,i=sign('I01')
        expect(i.locator('.hero')).to_contain_text('Second term')
        click(i,'go:classes')
        click(i,'class-info:T2-X-CS401')
        click(i,'go:roster:T2-X-CS401')
        click(i,'mark:S01-T2-X-CS401')
        i.locator('#mark').fill('85')
        i.locator('[form=mark-form]').click()
        click(i,'commit')
        i.locator('.saved-notice').wait_for()
        approve_result(url,'S01-T2-X-CS401',2)
        refresh(rp,r)
        click(r,'go:review')
        click(r,'review:S01-T2-X-CS401')
        click(r,'publish')
        click(r,'commit')
        r.locator('.saved-notice').wait_for()
        click(r,'go:events')
        expect(r.locator('.events')).to_contain_text('Systems & Interfaces')
        click(r,'go:setup')
        click(r,'go:setup:term')
        click(r,'registry:activate:T1')
        save_form(r)
        assert read(url,'S01')['registry']['results'][0]['mark']==85
        print('PASS New term, draft, publication, student registration, instructor marking and preserved results in Chromium')
        click(r,'go:students')
        click(r,'registry:import')
        csv=b'id,name,programme,year,status,phone\nST123,Alem Taye,CS,2,Active,\nST124,Test Student,UNKNOWN,4,Active,\n'
        r.locator('[type=file]').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':csv})
        save_form(r)
        expect(r.locator('#pop')).to_contain_text('1 imported')
        expect(r.locator('#pop')).to_contain_text('Row 3')
        click(r,'close')
        expect(r.locator('#student-directory')).to_contain_text('ST123')
        click(r,'registry:student:ST123')
        fill(r,programme='CSE',status='On leave')
        save_form(r)
        expect(r.locator('#student-directory')).to_contain_text('On leave')
        refresh(sp,s)
        click(s,'go:studentfile')
        expect(s.locator('#main')).to_contain_text('85 / 100')
        fits(sp,s)
        click(s,'registry:request')
        fill(s,field='year',proposed=2,reason='Completed first year')
        fits(sp,s)
        save_form(s)
        expect(s.locator('#main')).to_contain_text('Pending')
        refresh(rp,r)
        click(r,'go:corrections')
        click(r,'registry:review:1')
        fill(r,decision='Approved',response='Confirmed with the department')
        fits(rp,r)
        save_form(r)
        click(r,'registry:history')
        expect(r.locator('#pop')).to_contain_text('student corrected')
        refresh(sp,s)
        expect(s.locator('#main')).to_contain_text('Approved')
        expect(s.locator('.reg-info')).to_contain_text('Year of study2')
        assert not errors,errors
        browser.close()
        print('PASS Mixed CSV, phone layouts, programme and status edits, correction approval and audit history')


if __name__=='__main__':
    with TemporaryDirectory() as folder:
        base=Path(folder)
        upgrade_v1(base/'phase9')
        with running(base/'api') as url:
            boundaries(url)
        with running(base/'ui') as url:
            browser_flow(url)
        maintenance.backup(base/'ui',base/'backup')
        maintenance.restore(base/'backup',base/'restored')
        with running(base/'restored') as url:
            data=read(url,'S01')['registry']
            assert data['students'][0]['year']==2 and data['results'][0]['mark']==85
            assert data['corrections'][0]['status']=='Approved'
        print('PASS Restored academic history, imported profiles and published marks')
