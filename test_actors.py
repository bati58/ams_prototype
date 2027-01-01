"""End-to-end tests for the five-actor launcher, in isolated workspaces."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import secrets
import shutil

from playwright.sync_api import sync_playwright, expect

from actors import ActorAccounts
from qa import http
from verify import running


ROLES={'S01':'Student','I01':'Instructor','R01':'Registrar','A01':'Administrator','H01':'Head of Department'}


def choose(url, code):
    _,result,cookie=http(url,'/auth/actor',{'id':code})
    assert result['actor']==code and result['profile']['role']==ROLES[code]
    assert 'HttpOnly' in cookie and result['profile']['email']
    return cookie.split(';')[0],result['csrf']


def sign_out(page,portal):
    portal.locator('#identity').click()
    page.click('[data-account=logout]')
    page.click('[data-account=confirm]')
    expect(page.locator('#login-shortcuts')).to_be_visible()
    assert not page.locator('#login-shortcuts').evaluate('d=>d.open')


def browser_flow(url,pwd):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        page=browser.new_page(viewport={'width':1280,'height':920})
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)[:180]))
        page.set_default_timeout(15000)
        page.goto(url)
        summary=page.locator('#login-shortcuts summary')
        expect(summary).to_be_visible()
        expect(page.locator('#auth-title')).to_be_hidden()
        expect(page.locator('#auth-copy')).to_be_hidden()
        assert page.locator('#access > :last-child').get_attribute('id')=='login-shortcuts'
        assert summary.bounding_box()['y']>page.locator('#submit-login').bounding_box()['y']
        expect(page.locator('#upgrade-link')).to_be_hidden()
        expect(page.locator('#user-id')).to_have_attribute('type','email')
        expect(page.locator('#shortcut-list button')).to_have_count(5)
        expect(page.locator('#shortcut-list')).to_be_hidden()
        portal=page.frame_locator('#portal')
        for code,width in [('S01',320),('I01',390),('R01',768),('H01',1280),('A01',360)]:
            page.set_viewport_size({'width':width,'height':810})
            summary.press('Enter')
            button=page.locator('[data-login-id="'+code+'"]')
            expect(button).to_contain_text(ROLES[code])
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            with page.expect_request('**/auth/actor') as request:
                button.click()
            assert request.value.post_data_json=={'id':code}
            portal.locator('.hero').wait_for()
            expect(portal.locator('#identity')).to_contain_text(code)
            expect(portal.locator('#side, .dock').get_by_text('Profile',exact=True)).to_have_count(0)
            expect(portal.locator('#side, .dock').get_by_text('Settings',exact=True)).to_have_count(0)
            expect(portal.locator('#side, .dock').get_by_text('Change password',exact=True)).to_have_count(0)
            for key,title in [('profile','Profile'),('password','Change password')]:
                portal.locator('#identity').click()
                expect(page.locator('#account .option')).to_have_text(['Profile','Change password','Log out'])
                page.click('#account [data-account='+key+']')
                expect(portal.locator('main #account-title')).to_have_text(title)
                expect(portal.locator('#account-links')).to_have_count(0)
                expect(portal.locator('header')).to_be_visible()
                expect(portal.locator('main .hero')).to_be_hidden()
                expect(portal.locator('dialog[open]')).to_have_count(0)
                expect(page.locator('dialog[open]')).to_have_count(0)
                if width>=960:
                    expect(portal.locator('#side')).to_be_visible()
                assert portal.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth')
                portal.locator('[data-account=back]').click()
                expect(portal.locator('main .hero')).to_be_visible()
            if code!='A01':
                sign_out(page,portal)
        print('PASS All five role buttons sign in directly and logout collapses the list')
        print('PASS Profile and Change password stay inside each of the five portals')
        portal.locator('.hero #add').click()
        expect(portal.locator('main #editor')).to_be_visible()
        portal.locator('#name').fill('Draft')
        portal.locator('.dock [data-act="go:accounts"]').click()
        expect(portal.locator('main #leave-title')).to_be_visible()
        portal.locator('[data-act=keep-editing]').click()
        expect(portal.locator('#name')).to_have_value('Draft')
        portal.locator('.dock [data-act="go:accounts"]').click()
        portal.locator('[data-act=discard]').click()
        expect(portal.locator('tbody tr')).to_have_count(5)
        portal.locator('#add').click()
        portal.locator('#account-id').fill('NEW01')
        portal.locator('#name').fill('Test Student')
        portal.locator('#identity').click()
        page.click('[data-account=password]')
        expect(portal.locator('#editor')).to_be_hidden()
        portal.locator('[data-account=cancel]').click()
        expect(portal.locator('main #name')).to_have_value('Test Student')
        expect(portal.locator('#account-id')).to_have_value('NEW01')
        portal.locator('#email').fill('new@example.org')
        portal.locator('#dept').select_option('CSE')
        portal.locator('#save').click()
        expect(portal.locator('#initial-password')).to_be_focused()
        portal.locator('#initial-password').fill(pwd)
        portal.locator('#save').click()
        expect(portal.locator('#pop')).to_be_hidden()
        expect(portal.locator('tbody tr')).to_have_count(6)
        sign_out(page,portal)
        expect(page.locator('#shortcut-list button')).to_have_count(5)
        page.fill('#user-id','NEW@example.org')
        page.fill('#entry-key',pwd)
        page.click('#submit-login')
        portal.locator('.hero').wait_for()
        expect(portal.locator('#identity')).to_contain_text('NEW01')
        assert not errors,errors
        browser.close()
        print('PASS Mobile administrator registration and email login with the assigned password')


def run(folder):
    pwd=secrets.token_urlsafe(16)
    with running(folder,actors=True) as url:
        session=http(url,'/session')[1]
        assert not session['setup'] and not session['upgrade']
        assert {p['id']:p['role'] for p in session['actors']}==ROLES
        assert all(set(p)=={'id','role','name'} for p in session['actors'])
        for code in ('S02','H02','I02','OTHER',None,[]):
            http(url,'/auth/actor',{'id':code},expect=403)
        http(url,'/auth/setup',{'password':pwd},expect=409)
        browser_flow(url,pwd)
    with running(folder,actors=True) as url:
        admin=choose(url,'A01')
        directory=http(url,'/admin',{'action':'view'},admin)[1]
        assert len(directory['accounts'])==6 and pwd not in json.dumps(directory)
        assert 'hash' not in json.dumps(directory)
        assert http(url,'/auth/login',{'id':'new@example.org','password':pwd})[1]['actor']=='NEW01'
        http(url,'/auth/actor',{'id':'NEW01'},expect=403)
        head=choose(url,'H01')
        http(url,'/admin',{'action':'view'},head,403)
        record=next(x for x in directory['accounts'] if x['id']=='H01')
        http(url,'/admin',dict(record,action='edit',active=False),admin)
        http(url,'/auth/actor',{'id':'H01'},expect=401)
        http(url,'/department',{'action':'view'},head,401)
        print('PASS Restart, role enforcement, deactivation and exclusion of registered users from one-click access')
    private=folder.parent/'private'
    with running(private,initialize_sessions=False) as url:
        assert 'actors' not in http(url,'/session')[1]
        http(url,'/auth/actor',{'id':'A01'},expect=404)
    try:
        ActorAccounts(private)
    except RuntimeError as exc:
        assert '--data-dir' in str(exc)
    else:
        raise AssertionError('Private accounts must stay separate')
    print('PASS Private data directory cannot be opened for one-click access')


if __name__=='__main__':
    with TemporaryDirectory() as temp:
        run(Path(temp)/'actors')
