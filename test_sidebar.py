"""Compare real navigation in both editions, and exercise linked records offline."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
from playwright.sync_api import expect, sync_playwright
from tools.bundle import ROOT, render
from verify import running


def sign(page, actor):
    page.locator('#login-shortcuts summary').click()
    page.locator('[data-login-id="'+actor+'"]').click()
    f=page.frame_locator('#portal')
    f.locator('.hero').wait_for()
    return f


def logout(page,f):
    f.locator('#identity').click()
    page.locator('[data-account=logout]').click()
    page.locator('[data-account=confirm]').click()
    page.locator('#user-id').wait_for()


def compare(browser, server, offline):
    errors=[]
    for actor in ('S01','I01','R01','A01','H01'):
        menus=[]
        for url in (server,offline):
            page=browser.new_page(offline=url==offline,has_touch=True,reduced_motion='reduce',
                                  viewport={'width':1360,'height':880})
            page.set_default_timeout(10000)
            page.on('pageerror',lambda error:errors.append(str(error)[:200]))
            if url==offline:
                page.on('request',lambda req:errors.append(req.url[:120]) if req.url.startswith(('http:','https:')) else None)
            page.goto(url)
            f=sign(page,actor)
            # Only the badge value may vary between databases.
            menu=f.locator('#side .nav-scroll').evaluate("""el=>Array.from(
              el.querySelectorAll('.nav-heading,button'),item=>[
                item.dataset.group||item.dataset.act||'',item.querySelector('span')?.textContent||item.textContent])""")
            menus.append(menu)
            if url==offline:
                assert menus[0]==menus[1],(actor,menus)
                pages=[key for key,label in menu if key.startswith('go:')]
                for key in pages:
                    f.locator('#side [data-act="'+key+'"]').click()
                    expect(f.locator('main h1:visible').first).to_be_visible()
                    if key in ('go:transcript','go:reports','go:inbox','go:support'):
                        f.locator('main .report-content .panel').first.wait_for()
                    expect(f.locator('main')).not_to_contain_text('Records unavailable')
                    expect(f.locator('main .problem-panel')).to_have_count(0)
                    expect(f.locator('#side [aria-current=page]')).to_have_attribute('data-act',key)
                page.set_viewport_size({'width':360,'height':640})
                for key in pages:
                    f.locator('.dock [data-act=more]').tap()
                    f.locator('#navigation [data-act="'+key+'"]').tap()
                    expect(f.locator('#side [aria-current=page]')).to_have_attribute('data-act',key)
                    assert f.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(actor,key)
                print('PASS',actor,len(pages),'pages, identical menus, desktop and phone')
            page.close()
    assert not errors,errors


def linked_records(browser,url):
    page=browser.new_page(offline=True,reduced_motion='reduce',viewport={'width':1360,'height':890})
    page.set_default_timeout(9000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)[:200]))
    page.goto(url)
    def act(key):
        f.locator('[data-act="'+key+'"]:visible').first.click()
    def form(**values):
        for key,value in values.items():
            field=f.locator('#registry-form [name="'+key+'"]')
            if field.evaluate("e=>e.tagName==='SELECT'"):
                field.select_option(value)
            else:
                field.fill(value)
        f.locator('#reg-save').click()
        expect(f.locator('#registry-form')).to_have_count(0)
    def switch(actor):
        logout(page,f)
        return sign(page,actor)
    def body(text):
        expect(f.locator('main')).to_contain_text(text)
    f=sign(page,'R01')
    act('go:setup')
    act('registry:department')
    form(id='SCI',name='Science')
    body('Science')
    act('go:timetable')
    act('registry:room')
    form(id='LAB',name='Teaching lab',capacity='35')
    act('registry:lesson')
    form(offering='CSE210',room='LAB',day='1',start='09:00',end='10:00')
    body('Teaching lab')
    act('go:policy')
    act('registry:policy')
    form(approval='1')
    body('Required')
    act('go:grading')
    act('grade-edit')
    form(repeats='best')
    body('Scale v2')
    f=switch('A01')
    act('go:accounts')
    act('create')
    expect(f.locator('#dept option[value=SCI]')).to_have_count(1)
    act('close')
    f=switch('S01')
    act('go:studentfile')
    act('registry:request')
    form(field='phone',proposed='0911111111',reason='Update number')
    body('Pending')
    act('go:courses')
    act('course:CSE210')
    act('commit')
    f.locator('.saved-notice').wait_for()
    act('go:adddrop')
    body('3 pending credits')
    f=switch('H01')
    act('go:requests')
    act('decide:1')
    f.locator('#decision').select_option('Approved')
    f.locator('#decision-note').fill('Confirmed')
    f.locator('#save').click()
    expect(f.locator('#editor')).to_be_hidden()
    f=switch('I01')
    act('go:timetable')
    body('Teaching lab')
    act('go:assessments')
    act('components:CSE210')
    act('sample-parts')
    form()
    act('go:marks')
    act('mark:S01-CSE210')
    fields=f.locator('#score-form [name=score]')
    fields.nth(0).fill('35')
    fields.nth(1).fill('80')
    f.locator('[form=score-form]').click()
    body('83 / 100')
    act('commit')
    f.locator('.saved-notice').wait_for()
    f=switch('H01')
    act('go:approvals')
    act('result:S01-CSE210')
    f.locator('#result-decision').select_option('Approved')
    f.locator('#result-note').fill('Checked scores')
    f.locator('#save').click()
    expect(f.locator('#editor')).to_be_hidden()
    f=switch('R01')
    act('go:corrections')
    act('registry:review:1')
    form(decision='Approved',response='Corrected')
    act('go:students')
    act('registry:details:S01')
    body('0911111111')
    act('close')
    act('go:review')
    act('review:S01-CSE210')
    act('publish')
    act('commit')
    f.locator('.saved-notice').wait_for()
    act('go:reports')
    f.locator('[data-report=performance]').click()
    expect(f.locator('.section-report tfoot')).to_contain_text('83.00')
    f=switch('S01')
    act('go:timetable')
    body('Teaching lab')
    act('go:gpa')
    body('3.75')
    act('go:transcript')
    expect(f.locator('.grade-report')).to_contain_text('83')
    page.reload()
    expect(f.locator('.grade-report')).to_contain_text('3.75')
    act('go:studentfile')
    body('0911111111')
    assert not errors,errors
    print('PASS Offline setup, scheduling, requests, decisions, correction, weighted scores, publication, reports, GPA and transcript reload')
    page.close()


def main():
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        directory=Path(temp)
        target=directory/'AMS Standalone.html'
        shutil.copyfile(ROOT/'AMS-Standalone.html',target)
        assert target.read_bytes()==render(offline=True).encode('utf-8')
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        with running(directory/'local',actors=True) as url:
            compare(browser,url,target.as_uri())
        linked_records(browser,target.as_uri())
        browser.close()


if __name__=='__main__':
    main()
