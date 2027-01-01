"""Phase 11 tests on disposable SQLite copies, authenticated sessions and Chromium."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date,timedelta
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import app, catalogue, registry, maintenance, operations
from qa import request, http, login
from test_registry import save
from verify import running, read, write, message


TODAY=registry.today()
YESTERDAY=(date.fromisoformat(TODAY)-timedelta(days=1)).isoformat()
TOMORROW=(date.fromisoformat(TODAY)+timedelta(days=1)).isoformat()


def upgrade(folder):
    folder.mkdir()
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        db.executescript(app.DDL+operations.DDL)
        catalogue.migrate(db)
        registry.migrate(db)
        app.reset(db,'example')
        assert db.execute('PRAGMA user_version').fetchone()[0]==2
        old=db.execute('SELECT * FROM enrolment ORDER BY id').fetchall()
    app.init(folder)
    app.init(folder)
    with closing(app.open_db(folder/'sample.sqlite3')) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        assert db.execute('SELECT * FROM active_enrolment ORDER BY id').fetchall()==old
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
    print('PASS Version 2 migration retains existing records and runs twice')


def policy(url,**options):
    values=dict(term='T1',minimum=0,maximum=None,restrict_programme=False,clearance=False,approval=False,deadline=TODAY)
    return save(url,'policy',**{**values,**options})


def room(url,code,capacity=30):
    save(url,'room',term='T1',id=code,edit=False,name='Block '+code,capacity=capacity)


def session(url,course,room,start,end,status=200,**extra):
    return save(url,'lesson',status,term='T1',day=1,offering=course,room=room,start=start,end=end,**extra)


def add(url,who,*choices,status=200):
    return write(url,who,'registry.add',status,term='T1',offerings=list(choices))


def drop(url,who,course,version=1,status=200):
    return write(url,who,'registry.drop',status,term='T1',offering=course,version=version)


def decision(url,head,key,accept,expect=200):
    return http(url,'/department',dict(action='decide',id=key,series=read(url,'S01')['series'],
              decision='Approved' if accept else 'Rejected',reason='Checked at the department'),head,expect)[1]


def schedule_and_rules(url):
    write(url,'I01','registry.room',403,term='T1',id='B1',capacity=30,name='Block B',edit=False)
    write(url,'R01','registry.add',403,term='T1',offerings=['CSE210'])
    room(url,'R1')
    room(url,'R2')
    room(url,'R3',1)
    session(url,'CSE210','R1','09:00','10:00')
    assert 'Room conflict' in session(url,'CSE310','R1','09:30','10:30',409)['error']
    assert 'Instructor conflict' in session(url,'CSE220','R2','09:30','10:00',409)['error']
    session(url,'CSE220','R3','12:00','12:30',409)
    session(url,'CSE220','R2','10:00','10:00',400)
    session(url,'CSE220','R1','10:00','11:00')
    session(url,'CSE310','R2','09:30','10:15')
    save(url,'room',409,term='T1',id='R1',edit=True,name='Small room',capacity=1)
    closing_time=read(url,'I01')['schedule']['sessions'][1]
    session(url,'CSE220','R2','09:45','11:00',409,id=closing_time['id'])
    assert read(url,'I01')['schedule']['sessions'][1]==closing_time
    session(url,'CSE220','R1','10:00','11:15',id=closing_time['id'])
    assert len(read(url,'I01')['schedule']['sessions'])==2
    assert len(read(url,'I02')['schedule']['sessions'])==1
    assert not read(url,'S01')['schedule']['sessions']
    print('PASS Overlaps, adjacent sessions, room capacity, role isolation and personal timetables')
    profile=dict(id='S01',name='Hana Bekele',year=1,programme='CSE',phone='',edit=True)
    save(url,'student',status='On leave',**profile)
    assert 'active student record' in write(url,'S01','register',409,code='CSE210')['error']
    assert read(url,'S01')['offerings'][0]['left']==1
    save(url,'student',status='Active',**profile)
    policy(url,restrict_programme=True)
    before=read(url,'R01')
    write(url,'S02','register',409,code='CSE210')
    write(url,'S01','register',409,code='CSE310')
    assert read(url,'R01')==before
    policy(url,clearance=True)
    write(url,'S01','register',409,code='CSE210')
    save(url,'clearance',term='T1',student='S01',cleared=True)
    write(url,'S01','register',409,code='CSE310')
    save(url,'priorPass',term='T1',student='S01',course='CSE210',passed=True)
    assert 'clash' in add(url,'S01','CSE310','CSE210',status=409)['error']
    assert not read(url,'I01')['rows'] and not read(url,'I02')['rows']
    policy(url,minimum=6,maximum=6,clearance=True)
    assert read(url,'S01')['offerings'][0]['requiresBatch']
    write(url,'S01','register',409,code='CSE210')
    add(url,'S01','CSE210','CSE220','CSE310',status=409)
    full=add(url,'S01','CSE210','CSE220')
    assert full['schedule']['confirmed']==6 and len(full['schedule']['sessions'])==2
    drop(url,'S01','CSE210',status=409)
    assert 'credit' in write(url,'S01','register',409,code='CSE310')['error']
    policy(url,deadline=YESTERDAY)
    drop(url,'S01','CSE210',status=409)
    write(url,'S02','register',409,code='CSE310')
    policy(url)
    drop(url,'S01','CSE210')
    assert len(read(url,'I01')['rows'])==1
    drop(url,'S01','CSE210',status=409)
    write(url,'I01','submit',409,id='S01-CSE210',version=1,mark=77)
    write(url,'S01','register',code='CSE210')
    drop(url,'S01','CSE210',status=409)
    write(url,'I01','submit',409,id='S01-CSE210',version=1,mark=79)
    write(url,'I01','submit',id='S01-CSE210',version=2,mark=79)
    drop(url,'S01','CSE210',version=3,status=409)
    write(url,'R01','reset')
    policy(url)
    save(url,'term',id='T1',name='Sample term',year='Sample',start=TODAY,end=TOMORROW,
         opens=TODAY,closes=TODAY,edit=True)
    assert write(url,'S02','register',code='CSE310')['rows']
    assert 'clash' in write(url,'S02','register',409,code='CSE210')['error']
    assert not read(url,'I01')['rows']
    print('PASS Programme, clearance, pass, min/max load, atomic sets, date boundaries, drop and stale re-enrolment')


def approvals(url):
    head,other=login(url,'H01'),login(url,'H02')
    policy(url,approval=True)
    room(url,'MAIN')
    room(url,'HALL')
    session(url,'CSE210','MAIN','08:30','09:30')
    before=read(url,'S01')
    body=message(before,'register',code='CSE210')
    initial=request(url,body)[1]
    assert request(url,body)[1]==initial
    plan=initial['schedule']['plans'][0]['id']
    assert initial['offerings'][0]['left']==0 and not initial['rows'] and not read(url,'I01')['rows']
    assert not read(url,'S02')['schedule']['plans']
    assert not http(url,'/department',{'action':'view'},other)[1]['requests']
    assert not http(url,'/department',{'action':'view'},head)[1]['offerings'][0]['enrolled']
    seat=read(url,'R01')['registry']['offering'][0]
    assert seat['reserved']==1 and not seat['enrolled']
    write(url,'S02','register',409,code='CSE210')
    save(url,'offering',409,id='CSE210',section='T1-A',code='CSE210',instructor='I01',capacity=2,edit=True,published=False)
    decision(url,other,plan,True,403)
    decision(url,head,plan,False)
    decision(url,head,plan,False,409)
    assert read(url,'S01')['offerings'][0]['left']==1
    assert read(url,'S01')['schedule']['plans'][0]['reason']=='Checked at the department'
    print('PASS Pending reservation hidden from class lists, capacity protected, scoped denial releases once')
    batch=add(url,'S02','CSE210','CSE310')
    key=batch['schedule']['plans'][0]['id']
    assert batch['schedule']['reserved']==6
    assert 'clash' in session(url,'CSE310','HALL','09:00','10:00',409)['error']
    decision(url,head,key,True)
    assert not read(url,'I01')['rows']
    policy(url,deadline=YESTERDAY,approval=True)
    decision(url,other,key,True)
    assert len(read(url,'S02')['rows'])==2
    assert 'clash' in session(url,'CSE310','HALL','09:00','10:00',409)['error']
    inserted=session(url,'CSE310','HALL','09:30','10:00')['schedule']['sessions'][-1]
    save(url,'removeLesson',term='T1',id=inserted['id'],offering='CSE310')
    assert len(read(url,'S02')['schedule']['sessions'])==1
    assert len(read(url,'I01')['rows'])==len(read(url,'I02')['rows'])==1
    decision(url,head,key,True,409)
    drop(url,'S02','CSE210',status=409)
    policy(url,deadline=TOMORROW,approval=True)
    drop(url,'S02','CSE210')
    waiting=add(url,'S01','CSE210')['schedule']['plans'][0]['id']
    policy(url,clearance=True,approval=True)
    decision(url,head,waiting,True,409)
    assert not read(url,'I01')['rows']
    write(url,'S02','registry.cancelPlan',409,term='T1',id=waiting)
    policy(url,deadline=YESTERDAY,approval=True)
    write(url,'S01','registry.cancelPlan',term='T1',id=waiting)
    decision(url,head,waiting,True,409)
    print('PASS Multi-department approval, cancellation and rechecking eligibility before final approval')
    policy(url,approval=True)
    with ThreadPoolExecutor(2) as pool:
        for _ in range(25):
            write(url,'R01','reset')
            batch=[message(read(url,k),'register',code='CSE210') for k in ('S01','S02')]
            statuses=list(pool.map(lambda msg:request(url,msg,None)[0],batch))
            assert sorted(statuses)==[200,409]
            view=read(url,'R01')
            assert len(view['schedule']['plans'])==1 and not view['rows'] and view['offerings'][0]['left']==0
    print('PASS 25 concurrent final-seat trials with approval enabled')



def browser_flow(url,out=None):
    from playwright.sync_api import sync_playwright,expect
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        def sign(actor):
            p=browser.new_page(viewport={'width':1320,'height':870},reduced_motion='reduce')
            p.set_default_timeout(10000)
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
        def preview(p,name):
            if out:
                p.set_viewport_size(dict(width=1360,height=960))
                p.mouse.move(0,0)
                p.frame_locator('#portal').locator('#messages').filter(has_text='Changes saved').wait_for(state='hidden')
                p.wait_for_timeout(200)
                p.screenshot(path=out/(name+'.png'))
        rp,r=sign('R01')
        click(r,'go:timetable')
        click(r,'registry:room')
        fill(r,id='LAB',name='Computing lab 1',capacity=32)
        fits(rp,r)
        save_form(r)
        click(r,'registry:lesson')
        fill(r,offering='CSE210',room='LAB',day=1,start='09:00',end='10:00')
        fits(rp,r)
        save_form(r)
        click(r,'registry:lesson')
        fill(r,offering='CSE220',room='LAB',day=3,start='13:30',end='15:00')
        save_form(r)
        expect(r.locator('.lesson')).to_have_count(2)
        fits(rp,r)
        preview(rp,'Timetables')
        click(r,'go:policy')
        click(r,'registry:policy')
        fill(r,clearance=1,approval=1,deadline=TODAY,maximum=18)
        fits(rp,r)
        save_form(r)
        fits(rp,r)
        click(r,'go:policy:students')
        click(r,'registry:clearance:S01')
        fill(r,cleared=1)
        save_form(r)
        click(r,'registry:priorPass:S01')
        fill(r,course='CSE210',passed=1)
        save_form(r)
        click(r,'go:policy')
        preview(rp,'Registration-rules')
        ip,i=sign('I01')
        click(i,'go:timetable')
        expect(i.locator('.lesson')).to_have_count(2)
        fits(ip,i)
        sp,s=sign('S01')
        click(s,'go:adddrop')
        click(s,'registry:add')
        expect(s.locator('input[value=CSE310]')).to_be_disabled()
        expect(s.locator('#registry-form')).to_contain_text('No active department head')
        s.locator('input[value=CSE210]').check()
        fits(sp,s)
        save_form(s)
        expect(s.locator('main')).to_contain_text('Pending')
        fits(sp,s)
        preview(sp,'Add-drop')
        hp,h=sign('H01')
        click(h,'go:requests')
        fits(hp,h)
        h.locator('[data-act^="decide:"]').click()
        h.locator('#decision').select_option('Approved')
        h.locator('#decision-note').fill('Registration approved for this section.')
        fits(hp,h)
        preview(hp,'Department-approval')
        h.locator('#save').click()
        expect(h.locator('main')).to_contain_text('Approved')
        sp.close()
        sp,s=sign('S01')
        click(s,'go:timetable')
        expect(s.locator('.lesson')).to_have_count(1)
        expect(s.locator('.lesson')).to_contain_text('Computing lab 1')
        fits(sp,s)
        click(s,'go:adddrop')
        click(s,'registry:drop:CSE210')
        save_form(s)
        expect(s.locator('main')).to_contain_text('Dropped')
        click(s,'go:courses')
        click(s,'course:CSE210')
        click(s,'commit')
        expect(s.locator('.saved-notice')).to_contain_text('reserved pending approval')
        click(s,'go:adddrop')
        s.locator('[data-act^="registry:cancelPlan:"]').click()
        save_form(s)
        expect(s.locator('main')).to_contain_text('Cancelled')
        assert not errors,errors
        browser.close()
    print('PASS Chromium schedule, clearance, student request, review, confirmed class, drop and cancellation at 320–1320 px')


def main():
    with TemporaryDirectory() as temp:
        base=Path(temp)
        upgrade(base/'upgrade')
        with running(base/'rules') as url:
            schedule_and_rules(url)
        with running(base/'approvals') as url:
            approvals(url)
        maintenance.backup(base/'approvals',base/'copy')
        maintenance.restore(base/'copy',base/'restored')
        with running(base/'restored') as url:
            state=read(url,'R01')
            assert len(state['schedule']['plans'])==1 and state['offerings'][0]['left']==0
        print('PASS Restored pending request still holds its seat')
        with running(base/'browser',actors=True) as url:
            browser_flow(url)


if __name__=='__main__':
    main()
