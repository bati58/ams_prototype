"""Check the five shortcuts and shared staff workflows in the exported, offline HTML."""
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

from tools.bundle import render

ROOT = Path(__file__).resolve().parent
ACTORS = {
    'S01': 'Student', 'I01': 'Instructor', 'R01': 'Registrar',
    'A01': 'Administrator', 'H01': 'Head of Department',
}


def check_navigation(page, f):
    """Exercise the two scrolling regions and both versions of the module list."""
    page.set_viewport_size({'width': 1280, 'height': 500})
    side = f.locator('#side')
    header = f.locator('header')
    expect(f.locator('.hero-art')).to_have_count(0)
    brand = side.locator('.brand')
    school = side.locator('.school')
    top, bottom = brand.bounding_box(), school.bounding_box()
    assert side.locator('.nav-scroll').evaluate('e => {e.scrollTop = e.scrollHeight; return e.scrollTop > 0}')
    assert brand.bounding_box() == top and school.bounding_box() == bottom
    assert 0 < top['y'] and bottom['y'] + bottom['height'] < 500
    bar = header.bounding_box()
    assert bar['x'] > side.bounding_box()['x'] + side.bounding_box()['width']
    assert bar['y'] > 0 and bar['x'] + bar['width'] < 1280
    assert f.locator('html').evaluate('e => {e.scrollTop = e.scrollHeight; return e.scrollTop > 0}')
    assert header.bounding_box() == bar
    f.locator('html').evaluate('e => e.scrollTop = 0')
    toggle = side.locator('[data-group="Academics"]')
    toggle.press('Enter')
    expect(toggle).to_have_attribute('aria-expanded', 'false')
    expect(side.locator('[data-act="go:courses"]')).to_be_hidden()
    header.locator('[data-act=theme]').click()
    expect(toggle).to_have_attribute('aria-expanded', 'false')
    header.locator('[data-act=collapse]').click()
    expect(side.locator('[data-act="go:courses"]')).to_be_visible()
    header.locator('[data-act=collapse]').click()
    header.locator('[data-act=theme]').click()

    page.set_viewport_size({'width': 360, 'height': 570})
    header.locator('[data-act=drawer]').click()
    drawer = f.locator('#navigation[open]')
    drawer.locator('[data-group="Academics"]').press('Space')
    expect(drawer).to_be_visible()
    drawer.locator('[data-act="go:courses"]').click()
    expect(drawer).to_have_count(0)
    expect(header.locator('strong')).to_have_text('Courses')
    page.set_viewport_size({'width': 1360, 'height': 920})
    side.locator('[data-act="go:dashboard"]').click()
    expect(f.locator('.hero')).to_be_visible()
    print('PASS Pinned AMS and ASTU, inset header, keyboard, compact sidebar and mobile groups')


def run(page, url):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)[:200]))
    page.on('request', lambda req: errors.append(req.url[:120])
            if req.url.startswith(('http:', 'https:', 'file:')) and req.url != url else None)
    page.set_default_timeout(10000)
    page.goto(url)
    f = page.frame_locator('#portal')
    shortcuts = page.locator('#shortcut-list button')

    def act(key):
        f.locator(f'[data-act="{key}"]:visible').first.click()

    def login(account, email=None):
        if email:
            page.fill('#user-id', email)
            page.fill('#entry-key', 'AMSdemo7')
            page.click('#submit-login')
        else:
            page.click('#login-shortcuts summary')
            page.click(f'[data-login-id="{account}"]')
        f.locator('.hero').wait_for()
        expect(f.locator('#identity')).to_contain_text(account)

    def logout():
        act('identity')
        page.click('#account [data-account=logout]')
        page.click('#account [data-account=confirm]')
        page.locator('#user-id').wait_for()

    def save():
        f.locator('#save').click()
        expect(f.locator('#editor')).to_be_hidden()

    def commit():
        act('commit')
        f.locator('.saved-notice').wait_for()

    def mark(value):
        login('I01')
        act('mark:S01-CSE210')
        f.locator('#mark').fill(value)
        f.locator('[form=mark-form]').click()
        commit()
        logout()

    def review(decision, note):
        act('go:approvals')
        act('result:S01-CSE210')
        f.locator('#result-decision').select_option(decision)
        f.locator('#result-note').fill(note)
        save()
        logout()

    expect(shortcuts.locator('small')).to_have_text(list(ACTORS.values()))
    for account, role in ACTORS.items():
        expect(page.locator(f'[data-login-id="{account}"]')).to_contain_text(role)

    login('A01')
    act('identity')
    page.click('#account [data-account=profile]')
    expect(f.locator('main #account-page')).to_be_visible()
    f.locator('[data-account=back]').click()
    act('go:accounts')
    f.locator('#add').click()
    f.locator('#account-id').fill('NEW01')
    f.locator('#name').fill('Sample Student')
    f.locator('#email').fill('new@ams.example')
    f.locator('#dept').select_option('CSE')
    expect(f.locator('#initial-password')).to_have_count(0)
    save()
    expect(f.locator('#records')).to_contain_text('Sample Student')
    for active in (False, True):
        f.locator('[data-op=edit][data-id=H01]').click()
        f.locator('#active').set_checked(active)
        save()
        act('go:events')
        expect(f.locator('#records')).to_contain_text('Activated' if active else 'Deactivated')
        logout()
        expect(shortcuts).to_have_count(5 if active else 4)
        if not active:
            expect(page.locator('[data-login-id=H01]')).to_have_count(0)
            login('A01', 'admin@ams.example')
            act('go:accounts')
    login('NEW01', 'new@ams.example')
    act('course:CSE220')
    commit()
    logout()
    print('PASS Offline Administrator, account activation, activity, profile and email login')

    login('S01')
    check_navigation(page, f)
    act('course:CSE210')
    commit()
    logout()
    mark('78')
    login('H01')
    act('go:offerings')
    expect(f.locator('#records')).to_contain_text('CSE210')
    expect(f.locator('#records')).not_to_contain_text('CSE310')
    act('go:requests')
    expect(f.locator('main')).to_contain_text('Sample Student')
    review('Returned', 'Check coursework')
    mark('82')
    login('H01', 'head@ams.example')
    review('Approved', 'Revised mark confirmed')
    login('R01')
    act('review:S01-CSE210')
    expect(f.locator('#pop')).to_contain_text('Revised mark confirmed')
    act('publish')
    commit()
    logout()
    print('PASS Department scope, return, resubmission, approval and publication')

    login('H01')
    act('go:reports')
    f.locator('[data-report=performance]').click()
    expect(f.locator('#report-page tfoot')).to_contain_text('100%')
    with page.expect_download() as download:
        f.locator('[data-report=csv]').click()
    report = download.value.path().read_text(encoding='utf-8-sig')
    assert 'CSE210' in report and 'CSE310' not in report and '82' in report
    act('go:inbox')
    f.locator('[data-report=readAll]').click()
    expect(f.locator('.report-message.is-new')).to_have_count(0)
    logout()
    print('PASS Department reports, CSV and inbox with no external requests or script errors')
    login('R01')
    act('dataset')
    act('reset')
    act('reset-confirm')
    f.locator('.hero').wait_for()
    logout()
    login('S01')
    act('go:adddrop')
    act('registry:add')
    expect(f.locator('input[value=CSE310]')).to_be_disabled()
    f.locator('#reg-save').click()
    expect(f.locator('#error')).to_contain_text('Select one or more')
    for code in ('CSE210','CSE220'):
        f.locator('input[value='+code+']').check()
    f.locator('#reg-save').click()
    expect(f.locator('main')).to_contain_text('6 confirmed credits')
    act('registry:drop:CSE210')
    act('close')
    expect(f.locator('main')).to_contain_text('6 confirmed credits')
    act('registry:drop:CSE210')
    f.locator('#reg-save').click()
    expect(f.locator('main')).to_contain_text('3 confirmed credits')
    expect(f.locator('main')).to_contain_text('Dropped')
    page.reload()
    expect(f.locator('#identity')).to_contain_text('S01')
    expect(f.locator('header strong')).to_have_text('Add / drop')
    expect(f.locator('main')).to_contain_text('3 confirmed credits')
    logout()
    login('I01')
    act('go:marks')
    expect(f.locator('#list-data tbody')).not_to_contain_text('CSE210')
    expect(f.locator('#list-data tbody')).to_contain_text('CSE220')
    logout()
    login('H01')
    act('go:requests')
    expect(f.locator('main')).not_to_contain_text('CSE210')
    expect(f.locator('main')).to_contain_text('CSE220')
    logout()
    login('S01')
    act('go:adddrop')
    act('registry:add')
    f.locator('input[value=CSE210]').check()
    f.locator('#reg-save').click()
    expect(f.locator('main')).to_contain_text('6 confirmed credits')
    logout()
    mark('82')
    login('S01')
    act('go:adddrop')
    expect(f.locator('main')).to_contain_text('Only unassessed courses can be dropped')
    expect(f.locator('[data-act="registry:drop:CSE210"]')).to_have_count(0)
    expect(f.locator('[data-act="registry:drop:CSE220"]')).to_be_visible()
    logout()
    print('PASS Offline multi-course add, drop, history, reload, re-enrolment, roster and assessment lock')
    assert not errors, errors


if __name__ == '__main__':
    source = ROOT / 'AMS-Standalone.html'
    assert source.read_bytes() == render(offline=True).encode('utf-8'), 'Rebuild the standalone file'
    with TemporaryDirectory() as empty, sync_playwright() as pw:
        copy = Path(empty) / 'AMS Standalone.html'
        shutil.copyfile(source, copy)
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        run(browser.new_page(offline=True, reduced_motion='reduce', viewport={'width': 1360, 'height': 920}),
            copy.as_uri())
        browser.close()
