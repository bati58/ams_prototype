"""End-to-end notification and request checks for both five-actor editions."""
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from test_actors import sign_out
from verify import running


def exercise(browser,url):
    offline=url.startswith('file:')
    page=browser.new_page(offline=offline,viewport={'width':1280,'height':820},reduced_motion='reduce')
    page.set_default_timeout(12000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)[:250]))
    if offline:
        page.on('request',lambda req:errors.append(req.url[:150]) if req.url.startswith('http') else None)
    page.goto(url)
    f=page.frame_locator('#portal')
    toggle=f.locator('#notification-toggle')
    menu=f.locator('#notifications')
    count=toggle.locator('.notification-count')
    queue=f.locator('#support-page')
    form=f.locator('#support-form')
    send=f.locator('[form=support-form]')

    def fits():
        assert f.locator('html').evaluate('node=>node.scrollWidth<=node.clientWidth+1')

    def login(code,width=1280):
        page.set_viewport_size({'width':width,'height':810})
        page.click('#login-shortcuts summary')
        page.click('[data-login-id="'+code+'"]')
        f.locator('.hero').wait_for()
        expect(toggle).to_be_visible()
        expect(f.locator('#side [data-act="go:tasks"] .nav-count,#side [data-act="go:inbox"] .nav-count')).to_have_count(0)
        fits()

    def support():
        if page.viewport_size['width']<960:
            f.locator('[data-act=drawer]').click()
        f.locator('[data-act="go:support"]:visible').first.click()
        expect(queue.locator('[data-support=create]')).to_be_visible()
        expect(f.locator('header')).to_be_visible()
        expect(f.locator('#side [data-act="go:support"]')).to_have_attribute('aria-current','page')
        expect(queue).not_to_contain_text('Operations')
        expect(queue).not_to_contain_text('Export JSON')
        fits()

    login('S01',320)
    toggle.press('Enter')
    expect(menu.locator('.notification-list')).to_contain_text('caught up')
    fits()
    toggle.press('Escape')
    expect(menu).to_be_hidden()
    support()
    queue.locator('[data-support=create]').click()
    form.locator('input').fill('Course list unavailable')
    form.locator('textarea').fill('Private sample text')
    toggle.click()
    toggle.press('Escape')
    expect(form).to_be_visible()
    f.locator('#pop .action-back').click()
    f.locator('[data-act=keep-editing]').click()
    expect(form.locator('textarea')).to_have_value('Private sample text')
    send.click()
    expect(queue.locator('.report-message')).to_contain_text('Open')
    fits()
    sign_out(page,f)

    for code in ('R01','I01','H01'):
        login(code)
        support()
        expect(queue).to_contain_text('No requests yet')
        toggle.click()
        expect(menu.locator('.notification-list')).to_contain_text('caught up')
        expect(menu).not_to_contain_text('Private sample text')
        menu.locator('.notification-all').click()
        expect(f.locator('#report-page')).to_contain_text('0 unread')
        sign_out(page,f)

    login('A01',390)
    f.locator('[data-act=drawer]').click()
    drawer=f.locator('#navigation[open]')
    expect(drawer.locator('nav [data-act]')).to_have_text(['Dashboard','Accounts','Activity log'])
    drawer.get_by_role('button',name='Close navigation').click()
    expect(count).to_have_text('1')
    toggle.click()
    expect(menu).to_contain_text('Support request #1')
    expect(menu).not_to_contain_text('Private sample text')
    expect(menu.locator('time')).to_be_visible()
    fits()
    menu.locator('[data-notice="0"]').click()
    expect(count).to_have_count(0)
    menu.locator('.notification-all').click()
    expect(f.locator('#report-page')).to_contain_text('0 unread')
    expect(f.locator('#report-page [data-report^="email-"]')).to_have_count(0)
    expect(f.locator('#report-page')).not_to_contain_text('Test email')
    f.locator('#report-page [data-act="go:support"]').click()
    for action,label in [('start','In progress'),('resolve','Resolved')]:
        queue.locator('[data-support="1"]').click()
        expect(f.locator('#pop')).to_contain_text('Private sample text')
        form.locator('select').select_option(action)
        form.locator('textarea').fill('Admin response '+action)
        fits()
        send.click()
        expect(queue.locator('.report-message')).to_contain_text(label)
    sign_out(page,f)

    login('S01')
    expect(count).to_have_text('2')
    toggle.click()
    expect(menu.locator('article.is-new')).to_have_count(2)
    menu.locator('.notification-all').click()
    expect(f.locator('.report-message.is-new')).to_have_count(2)
    toggle.click()
    menu.locator('[data-notice=all]').click()
    expect(count).to_have_count(0)
    expect(f.locator('.report-message.is-new')).to_have_count(0)
    f.locator('main h1').click()
    expect(menu).to_be_hidden()
    support()
    queue.locator('[data-support="1"]').click()
    expect(f.locator('#pop')).to_contain_text('Admin response resolve')
    form.locator('textarea').fill('Please review again')
    send.click()
    expect(queue.locator('.report-message')).to_contain_text('Open')
    sign_out(page,f)
    login('S01')
    toggle.click()
    expect(menu.locator('article')).to_have_count(2)
    expect(menu.locator('article.is-new')).to_have_count(0)
    assert not errors,errors
    page.close()
    print('PASS', 'Standalone' if offline else 'Server', 'five roles, private requests, updates, reopening, unread state, keyboard and mobile views')


if __name__=='__main__':
    with TemporaryDirectory() as tmp, running(Path(tmp),actors=True) as server, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        exercise(browser,server)
        exercise(browser,Path(__file__).with_name('AMS-Standalone.html').as_uri())
        browser.close()
