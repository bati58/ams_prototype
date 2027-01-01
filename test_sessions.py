"""Browser sessions in an isolated offline profile and a disposable classroom."""
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from verify import running


def login(page, actor):
    page.click('#login-shortcuts summary')
    page.click(f'[data-login-id="{actor}"]')
    portal = page.frame_locator('#portal')
    expect(portal.locator('.hero')).to_be_visible()
    expect(portal.locator('#identity')).to_contain_text(actor)
    return portal


def logout(page, portal):
    portal.locator('#identity').click()
    page.click('[data-account=logout]')
    page.click('[data-account=confirm]')
    expect(page.locator('#user-id')).to_be_visible()


def run(browser, url, offline):
    ctx = browser.new_context(offline=offline, reduced_motion='reduce', viewport={'width':1280,'height':850})
    ctx.set_default_timeout(10000)
    errors = []
    ctx.on('weberror', lambda error: errors.append(str(error.error)))
    page = ctx.new_page()
    page.clock.install()
    page.goto(url)
    key = 'astu.ams.' + ('offline.v1.' if offline else 'portal.v2.') + 'session'
    def saved():
        return page.evaluate('key=>JSON.parse(sessionStorage.getItem(key))', key)

    for actor, module in [('S01','courses'), ('I01','marks'), ('A01','accounts'),
                          ('H01','offerings'), ('R01','support' if offline else 'setup')]:
        portal = login(page, actor)
        portal.locator(f'#side [data-act="go:{module}"]').click()
        if module == 'setup':
            portal.locator('[data-act="go:setup:offering"]').click()
        if actor == 'S01':
            cdp = ctx.new_cdp_session(page)
            with page.expect_navigation():
                cdp.send('Page.reload', {'ignoreCache':True})
            cdp.detach()
        else:
            page.reload()
        expect(portal.locator('#identity')).to_contain_text(actor)
        expect(portal.locator(f'#side [data-act="go:{module}"]')).to_have_attribute('data-module-current','')
        if module == 'setup':
            expect(portal.locator('[data-act="go:setup:offering"]')).to_have_attribute('aria-pressed','true')
        assert saved()['page'] == module
        if actor == 'A01':
            portal.locator('#add').click()
            portal.locator('#name').fill('Unsaved name')
            assert 'Unsaved name' not in str(saved())
            page.reload()
            expect(portal.locator('#records')).to_be_visible()
            expect(portal.locator('#editor')).to_have_count(0)
        if actor != 'R01':
            logout(page, portal)
            assert saved() is None
    fresh = ctx.new_page()
    fresh.goto(url)
    expect(fresh.locator('#user-id')).to_be_visible()
    fresh.close()
    # A popup can start with a copy of the opener's sessionStorage.
    with page.expect_popup() as popup:
        page.evaluate("window.open(location.href, '_blank'); void 0")
    expect(popup.value.locator('#user-id')).to_be_visible()
    if offline:
        other = login(popup.value,'S01')
        popup.value.reload()
        expect(other.locator('#identity')).to_contain_text('S01')
    popup.value.close()
    portal.locator('#identity').click()
    page.click('[data-account=profile]')
    page.reload()
    expect(portal.locator('#account-title')).to_have_text('Profile')
    portal.locator('[data-account=back]').click()
    expect(portal.locator(f'#side [data-act="go:{module}"]')).to_have_attribute('data-module-current','')
    print('PASS All roles restore their own modules, profile and underlying page. A fresh tab requires login.')

    warning = page.locator('#idle-warning')
    page.clock.fast_forward(27*60*1000)
    expect(warning).to_be_hidden()
    page.clock.fast_forward(61*1000)
    expect(warning).to_be_visible()
    page.reload()
    expect(warning).to_be_visible()
    page.set_viewport_size({'width':320,'height':570})
    assert warning.evaluate('e=>e.scrollWidth<=e.clientWidth')
    page.click('#idle-stay')
    expect(warning).to_be_hidden()
    expect(portal.locator('#identity')).to_contain_text('R01')
    page.clock.fast_forward(29*60*1000)
    expect(warning).to_be_visible()
    page.clock.fast_forward(61*1000)
    expect(page.locator('#hint')).to_contain_text('30 minutes')
    assert saved() is None
    page.reload()
    expect(page.locator('#user-id')).to_be_visible()
    portal = login(page,'S01')
    page.clock.fast_forward(29*60*1000)
    page.click('#idle-logout')
    expect(page.locator('#user-id')).to_be_visible()
    assert saved() is None
    print('PASS Warning survives refresh, Stay signed in extends activity, idle expiry and explicit logout clear the session.')

    if offline:
        page.set_viewport_size({'width':1280,'height':850})
        portal = login(page,'S01')
        stale = saved()
        admin = ctx.new_page()
        admin.goto(url)
        staff = login(admin,'A01')
        staff.locator('#side [data-act="go:accounts"]').click()
        staff.locator('[data-op=edit][data-id=S01]').click()
        staff.locator('#active').uncheck()
        staff.locator('#save').click()
        expect(page.locator('#user-id')).to_be_visible()
        page.evaluate('([k,v])=>sessionStorage.setItem(k,JSON.stringify(v))',[key,stale])
        page.reload()
        expect(page.locator('#user-id')).to_be_visible()
        assert saved() is None
        admin.close()
        portal=login(page,'I01')
        stale=saved()
        portal.locator('#identity').click()
        page.click('[data-account=password]')
        for field,value in [('current','AMSdemo7'),('new','Changed123'),('repeat','Changed123')]:
            portal.locator('#pw-'+field).fill(value)
        portal.locator('[form=password-change]').click()
        expect(page.locator('#hint')).to_contain_text('Password updated')
        assert saved() is None
        page.evaluate('([k,v])=>sessionStorage.setItem(k,JSON.stringify(v))',[key,stale])
        page.reload()
        expect(page.locator('#user-id')).to_be_visible()
        assert saved() is None
        print('PASS Deactivation and password changes reject stale standalone sessions.')
        page.fill('#user-id','I01')
        page.fill('#entry-key','Changed123')
        page.click('#submit-login')
        expect(portal.locator('.hero')).to_be_visible()
        assert 'Changed123' not in str(saved())
        page.reload()
        expect(portal.locator('#identity')).to_contain_text('I01')
        # Simulate a suspended browser restoring an old tab without a timer tick.
        page.add_init_script("""if (top===window) {
            const key='astu.ams.offline.v1.session';
            const tab=JSON.parse(sessionStorage.getItem(key));
            tab.activeAt=Date.now()-31*60*1000;
            sessionStorage.setItem(key,JSON.stringify(tab));
        }""")
        page.reload()
        expect(page.locator('#user-id')).to_be_visible()
        assert saved() is None
    assert not errors,errors
    ctx.close()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        try:
            run(browser,Path(__file__).with_name('AMS-Standalone.html').resolve().as_uri(),True)
            with running(Path(tmp)/'classroom',actors=True) as address:
                run(browser,address,False)
        finally:
            browser.close()
