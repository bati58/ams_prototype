"""Exercise Phase 9 on disposable accounts, sessions and databases."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import secrets
import shutil
import sqlite3
import time

import app
import maintenance
from directory import HEAD, Invalid
from qa import TEST_PASSWORD, http, login, sessions
from security import Accounts, hash_password
from verify import running, read, message


def upgrade(folder):
    folder.mkdir()
    with closing(sqlite3.connect(folder/'accounts.sqlite3')) as db, db:
        db.execute("""CREATE TABLE account(id TEXT PRIMARY KEY,hash BLOB NOT NULL,
                   attempts INTEGER NOT NULL DEFAULT 0,locked_until REAL NOT NULL DEFAULT 0)""")
        old={k:hash_password(TEST_PASSWORD.encode()) for k in app.ROLES}
        db.executemany('INSERT INTO account(id,hash) VALUES(?,?)',old.items())
    accounts=Accounts(folder,app.ROLES)
    assert accounts.describe('')['upgrade']
    new=secrets.token_urlsafe(16)
    try:
        accounts.setup(new,'incorrect')
        raise AssertionError('Upgrade should require R01')
    except Invalid as exc:
        assert exc.status==401
    from playwright.sync_api import sync_playwright, expect
    with running(folder,initialize_sessions=False) as url, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        page=browser.new_page(viewport={'width':360,'height':800})
        page.goto(url)
        expect(page.locator('#auth-title')).to_have_text('Sign in')
        assert not page.locator('[data-demo],#demo-picker,#sign-modes').count()
        expect(page.locator('#upgrade-key')).to_be_hidden()
        assert http(url,'/session')[1]['upgrade']
        expect(page.locator('#user-id')).to_be_visible()
        expect(page.locator('#login-shortcuts')).to_be_hidden()
        page.fill('#user-id','R01')
        page.fill('#entry-key',TEST_PASSWORD)
        page.click('#submit-login')
        portal=page.frame_locator('#portal')
        portal.locator('.hero').wait_for()
        page.reload()
        portal.locator('.hero').wait_for()
        expect(page.locator('#session-only')).to_have_count(0)
        portal.locator('.identity').click()
        page.click('[data-account=logout]')
        page.click('[data-account=confirm]')
        page.wait_for_selector('#user-id')
        expect(page.locator('#upgrade-key')).to_be_hidden()
        expect(page.locator('#login-shortcuts')).to_be_hidden()
        page.click('#upgrade-link')
        expect(page.locator('#login-shortcuts')).to_be_hidden()
        expect(page.locator('#auth-title')).to_have_text('Add staff accounts')
        page.fill('#upgrade-key',TEST_PASSWORD)
        page.fill('#entry-key',new)
        page.fill('#confirm-key',new)
        page.click('#submit-login')
        expect(page.locator('#hint')).to_contain_text('Staff accounts added',timeout=20000)
        assert page.input_value('#user-id')=='A01'
        expect(page.locator('#login-shortcuts')).to_be_hidden()
        login(url,'S01')
        login(url,'A01',new)
        browser.close()
    with closing(accounts.connect()) as db:
        hashes=dict(db.execute('SELECT id,hash FROM account'))
        assert len(hashes)==8 and all(hashes[k]==h for k,h in old.items())
    token,info=accounts.create('A01',new,'')
    link=accounts.admin(token,info['csrf'],dict(action='recovery',id='H01',revision=1))
    assert link['expiresIn']==900
    def expired(service):
        try:
            service.recover(link['resetToken'],secrets.token_urlsafe(16))
            raise AssertionError('Expired link accepted')
        except Invalid as exc:
            assert exc.status==400
    expired(Accounts(folder,app.ROLES))
    with patch('security.time.monotonic',return_value=time.monotonic()+901):
        expired(accounts)
    print('PASS Upgrade checks the Registrar, preserves passwords and expires links after 15 minutes or restart')


def endpoints(url):
    admin=login(url,'A01')
    heads=[login(url,user) for user in ('H01','H02')]
    def manage(msg,expect=200):
        return http(url,'/admin',msg,admin,expect)[1]
    def dept(session,action='view',expect=200,**extra):
        return http(url,'/department',dict(action=action,**extra),session,expect)[1]
    view=dict(action='view')
    for s in [*sessions.values(),*heads]:
        http(url,'/admin',view,s,403)
    for s in [*sessions.values(),admin]:
        dept(s,expect=403)
    for s in [*heads,admin]:
        http(url,'/api',dict(dataset='sample',action='view'),s,403)
        attempt=message(read(url,'I01','example'),'submit',id='S01-CSE220',version=1,mark=73)
        del attempt['actor']
        http(url,'/api',attempt,s,403)
    http(url,'/admin',view,(admin[0],'wrong'),403)
    manage(dict(action='view',actor='H01'),403)
    print('PASS Role boundaries, session identity and CSRF checks include both new portals')
    for i,head in enumerate(heads):
        own,other=dept(head),dept(heads[1-i])
        assert own['department']==('CSE','IT')[i] and len(own['offerings'])==(2,1)[i]
        assert [p['id'] for p in own['staff']]==[('I01','I02')[i]]
        dept(head,department=other['department'],expect=403)
        for op,key in [('staff','staff'),('offering','offerings')]:
            for rec in own[key]:
                assert dept(head,op,id=rec['id'])['record']==rec
            for rec in other[key]:
                dept(head,op,id=rec['id'],expect=403)
        assert 'mark' not in json.dumps(own) and 'email' not in json.dumps(own)
    print('PASS Each head sees only their department, including direct staff and offering reads')
    new=dict(id='NEW01',name='Liya Abebe',role='Student',department='IT',email='liya@example.org')
    first=secrets.token_urlsafe(16)
    create=dict(new,action='create',password=first)
    manage(dict(create,email=''),400)
    manage(dict(create,password='short'),400)
    manage(dict(new,action='create'),400)
    manage(dict(create,department='Unknown'),400)
    result=manage(create)
    manage(create,409)
    manage(dict(create,id='NEW02',email=new['email'].upper()),409)
    assert 'resetToken' not in result and first not in json.dumps(result)
    assert http(url,'/auth/login',dict(id=new['email'],password=first))[1]['actor']==new['id']
    token=manage(dict(action='recovery',id=new['id'],revision=1))['resetToken']
    pwd=secrets.token_urlsafe(16)
    def use(key):
        return http(url,'/auth/recover',dict(token=key,password=pwd),expect=None)[0]
    with ThreadPoolExecutor(2) as workers:
        assert sorted(workers.map(use,[token,token]))==[200,400]
    assert http(url,'/auth/login',dict(id=new['email'].upper(),password=pwd))[1]['actor']==new['id']
    student=login(url,new['id'],pwd)
    state=http(url,'/api',dict(action='view',dataset='sample'),student)[1]
    http(url,'/api',message(state,'register',code='CSE220'),student)
    teacher=read(url,'I01')
    assert teacher['people']['NEW01']['name']==new['name'] and 'email' not in teacher['people']['NEW01']
    print('PASS New account, unique email, single-use link under concurrent requests and academic registration')
    recovery=dict(action='recovery',id=new['id'],revision=2)
    previous=manage(recovery)['resetToken']
    current=manage(recovery)['resetToken']
    assert use(previous)==400
    edit=dict(new,action='edit',active=False,revision=2)
    manage(edit)
    manage(edit,409)
    assert use(current)==400
    http(url,'/api',dict(action='view',dataset='sample'),student,401)
    http(url,'/auth/login',dict(id=new['id'],password=pwd),expect=401)
    manage(dict(edit,active=True,role=HEAD,revision=3))
    promoted=login(url,new['id'],pwd)
    assert dept(promoted)['department']=='IT'
    http(url,'/api',dict(action='view',dataset='sample'),promoted,403)
    manage(dict(edit,active=True,role=HEAD,department='CSE',revision=4))
    dept(promoted,expect=401)
    assert dept(login(url,new['id'],pwd))['department']=='CSE'
    directory=manage(view)
    own=next(x for x in directory['accounts'] if x['id']=='A01')
    manage(dict(own,action='edit',active=False),409)
    manage(dict(own,action='edit',role='Registrar',active=True),409)
    events=[e for e in directory['events'] if e['target']==new['id']]
    assert {e['action'] for e in events}=={'Created','Recovery issued','Password reset','Updated','Activated','Deactivated','Signed in'}
    assert all(e['actor'] in ('A01','NEW01') and e['time'] for e in events)
    assert not any(secret in json.dumps(directory) for secret in (pwd,current,previous,token,'"hash"'))
    print('PASS Revocation, stale accounts, role and department changes, audit trail and self-protection')
    tutor=next(x for x in directory['accounts'] if x['id']=='I01')
    changed=dict(tutor,active=True,action='edit',department='IT')
    manage(changed)
    http(url,'/api',dict(action='view',dataset='sample'),sessions['I01'],401)
    moved=login(url,'I01')
    after=http(url,'/api',dict(action='view',dataset='sample'),moved)[1]
    assert not after['rows'] and not after['offerings']
    http(url,'/api',message(after,'submit',id='NEW01-CSE220',version=1,mark=80),moved,403)
    assert not dept(heads[0])['staff'] and all(c['instructor'] is None for c in dept(heads[0])['offerings'])
    manage(dict(changed,department='CSE',revision=2))
    print('PASS Moving an instructor removes the former roster and prevents submitting a mark')


def browser_flows(url):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        errors=[]
        def visit(address,width):
            p=browser.new_page(viewport={'width':width,'height':850})
            p.on('pageerror',lambda e:errors.append(str(e)[:240]))
            p.set_default_timeout(12000)
            p.goto(address)
            return p
        def sign(p,user,password=TEST_PASSWORD):
            p.fill('#user-id',user)
            p.fill('#entry-key',password)
            p.click('#submit-login')
            return p.frame_locator('#portal')
        def size(f):
            assert f.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth')
        page=visit(url,1280)
        a=sign(page,'A01')
        expect(a.locator('.hero')).to_contain_text('Welcome')
        expect(a.locator('.metric')).to_have_count(3)
        expect(a.locator('#side nav [data-act]')).to_have_text(['Dashboard','Accounts','Activity log'])
        a.locator('[data-act=collapse]').click()
        expect(a.locator('#shell')).to_have_class('compact')
        a.locator('[data-act=collapse]').click()
        a.locator('.legend .key').first.click()
        expect(a.locator('#role-filter')).to_have_value('Student')
        a.locator('#role-filter').select_option('')
        expect(a.locator('#title')).to_have_text('Account directory')
        a.locator('#add').click()
        expect(a.locator('main #editor')).to_be_visible()
        expect(a.locator('dialog[open]')).to_have_count(0)
        expect(a.locator('#side')).to_be_visible()
        a.locator('#account-id').fill('Test01')
        a.locator('#name').fill('Test Student')
        a.locator('#email').fill('student@example.org')
        a.locator('#dept').select_option('CSE')
        a.locator('#initial-password').fill(secrets.token_urlsafe(16))
        a.locator('#save').click()
        expect(a.locator('#pop')).to_be_hidden()
        a.locator('[data-op=recovery][data-id=TEST01]').click()
        a.locator('#save').click()
        link=a.locator('#link').input_value()
        assert link.startswith(url+'/#reset=')
        a.locator('#cancel').click()
        visitor=visit(link,390)
        visitor.wait_for_selector('#confirm-key')
        expect(visitor.locator('#login-shortcuts')).to_be_hidden()
        assert '#' not in visitor.url
        pwd=secrets.token_urlsafe(16)
        visitor.fill('#entry-key',pwd)
        visitor.fill('#confirm-key',pwd)
        visitor.click('#submit-login')
        expect(visitor.locator('#hint')).to_contain_text('Password saved')
        v=sign(visitor,'student@example.org',pwd)
        v.locator('.hero').wait_for()
        expect(v.locator('.identity-label')).to_contain_text('TEST01')
        page.set_viewport_size({'width':360,'height':800})
        a.locator('#reload').click()
        expect(a.locator('#shell')).not_to_have_attribute('aria-busy','true')
        a.locator('#search').fill('Test Student')
        expect(a.locator('tbody tr')).to_have_count(1)
        size(a)
        a.locator('[data-op=edit]').click()
        a.locator('#active').uncheck()
        a.locator('#save').click()
        expect(a.locator('#records')).to_contain_text('Inactive')
        visitor.evaluate("document.getElementById('portal').contentWindow.dispatchEvent(new Event('ams-refresh'))")
        visitor.wait_for_selector('#user-id')
        a.locator('.dock [data-act="go:events"]').click()
        expect(a.locator('#records')).to_contain_text('Deactivated')
        a.locator('#records [data-act^="event:"]').first.click()
        expect(a.locator('main #pop-title')).to_have_text('Account activity')
        expect(a.locator('main #fields')).to_contain_text('Deactivated')
        a.locator('.action-back').click()
        expect(a.locator('#records')).to_be_visible()
        size(a)
        a.locator('[data-act=drawer]').click()
        a.locator('.drawer [data-act="go:accounts"]').click()
        a.locator('[data-op=recovery][data-id=H01]').click()
        a.locator('#save').click()
        expect(a.locator('#link')).to_be_visible()
        a.locator('#cancel').click()
        a.locator('#identity').click()
        page.click('[data-account=password]')
        expect(a.locator('main #account-title')).to_have_text('Change password')
        expect(page.locator('dialog[open]')).to_have_count(0)
        a.locator('[data-account=cancel]').click()
        a.locator('header [data-act=theme]').click()
        expect(a.locator('html')).to_have_attribute('data-theme','light')
        page.set_viewport_size({'width':1280,'height':800})
        a.locator('header [data-act=collapse]').click()
        page.reload()
        expect(a.locator('.hero')).to_be_visible()
        expect(a.locator('#shell')).to_have_class('compact')
        a.locator('#side [data-act="go:accounts"]').click()
        expect(a.locator('#title')).to_have_text('Account directory')
        a.locator('#reload').focus()
        page.keyboard.press('/')
        a.locator('#jump-query').fill('TEST01')
        a.locator('#jump-query').press('Enter')
        expect(a.locator('#account-id')).to_have_value('TEST01')
        a.locator('#cancel').click()
        for user,who,code,width in [('H01','I01','CSE210',360),('H02','I02','CSE310',1280)]:
            head=visit(url,width)
            h=sign(head,user)
            expect(h.locator('.hero')).to_contain_text('Welcome')
            expect(h.locator('.metric')).to_have_count(3)
            expect(h.locator('#side nav [data-act]')).to_have_text(['Dashboard','Inbox','Instructors','Course offerings','Registrations','Result approvals','Reports'])
            h.locator('#identity').click()
            head.click('#account [data-account=profile]')
            expect(h.locator('main #account-title')).to_have_text('Profile')
            expect(h.locator('main #account-content')).to_contain_text('Head of Department')
            head.reload()
            expect(h.locator('main #account-title')).to_have_text('Profile')
            h.locator('[data-account=back]').click()
            h.locator('.metric[data-act="go:staff"]').click()
            expect(h.locator('#records')).to_contain_text(who)
            h.locator('[data-op=staff]').click()
            expect(h.locator('main #fields')).to_contain_text(code)
            expect(h.locator('dialog[open]')).to_have_count(0)
            h.locator('#cancel').click()
            h.locator('[data-act="go:offerings"]:visible').first.click()
            size(h)
            h.locator('[data-id="'+code+'"]').click()
            expect(h.locator('#fields')).to_contain_text('Enrolments')
        assert not errors,errors
        browser.close()
        print('PASS Chromium desktop and phone portals, link, sign-in by email, deactivation, activity log and department details')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        upgrade(Path(tmp)/'legacy')
        with running(Path(tmp)/'new') as url:
            endpoints(url)
            browser_flows(url)
        base=Path(tmp)
        maintenance.backup(base/'new',base/'copy')
        maintenance.restore(base/'copy',base/'restored')
        restored=Accounts(base/'restored',app.ROLES)
        token,user=restored.create('A01',TEST_PASSWORD,'')
        directory=restored.admin(token,user['csrf'],{'action':'view'})
        assert not restored.directory()['TEST01']['active']
        assert any(e['target']=='TEST01' and e['action']=='Deactivated' for e in directory['events'])
        print('PASS Restored accounts retain deactivation and account history')
