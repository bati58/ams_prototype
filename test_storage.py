"""Exercise the generated file with isolated profiles and simulated storage errors."""
from pathlib import Path
import os, shutil, sys
from playwright.sync_api import sync_playwright, expect

URL = Path(sys.argv[1] if len(sys.argv)>1 else 'AMS-Standalone.html').resolve().as_uri()
KEY = 'astu.ams.offline.v1.sample'


def login(page, who):
    page.set_default_timeout(6500)
    page.fill('#user-id', who)
    page.fill('#entry-key', 'AMSdemo7')
    page.click('#submit-login')
    return page.frame_locator('#portal')


def act(f, key):
    f.locator('[data-act="'+key+'"]:visible').first.click()


def logout(page, f):
    act(f,'identity')
    page.click('[data-account=logout]')
    page.click('[data-account=confirm]')
    page.locator('#user-id').wait_for()


def run(browser):
    p = browser.new_page(offline=True)
    p.goto(URL)
    f = login(p,'S01')
    act(f,'course:CSE210')
    original = p.evaluate('k=>localStorage.getItem(k)',KEY)
    p.evaluate("""k=>{
        const save=Storage.prototype.setItem;
        Storage.prototype.setItem=function(name,value){
          if(name===k)throw new DOMException('Full','QuotaExceededError');
          save.call(this,name,value);
        };
        window.restoreStore=()=>{Storage.prototype.setItem=save};
    }""",KEY)
    act(f,'commit')
    expect(f.locator('.save-problem')).to_contain_text('Could not save')
    assert not f.locator('.saved-notice').count()
    assert original==p.evaluate('k=>localStorage.getItem(k)',KEY)
    p.evaluate('restoreStore()')
    act(f,'commit')
    f.locator('.saved-notice').wait_for()
    p.reload()
    f.locator('.hero').wait_for()
    expect(f.locator('#identity')).to_contain_text('S01')
    db = p.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)
    assert len(db['academic']['rows'])==len(db['academic']['events'])==1
    print('PASS Failed save preserved original, retry survived reload exactly once')
    logout(p,f)
    f=login(p,'R01')
    f.locator('.hero').wait_for()
    for raw in ['{broken','', '{"version":"x"}', *[
        p.evaluate("""([k,field])=>{const d=JSON.parse(localStorage.getItem(k));
          if(field==='academic')d.academic.events=[{}];else d[field]=[{}];return JSON.stringify(d)}""",[KEY,key])
        for key in ['academic','cases','reviews']]]:
        p.evaluate("""([k,v])=>{localStorage.setItem(k,v);
          localStorage.setItem('astu.ams.offline.v1.example','preserve');
          localStorage.setItem('astu.ams.offline.eval.sample.R01','[]')}""",[KEY,raw])
        p.reload()
        expect(f.locator('#identity')).to_contain_text('R01')
        expect(f.locator('.problem-panel')).to_contain_text('damaged')
        with p.expect_download() as dl:
            act(f,'export-damaged')
        assert dl.value.path().read_bytes()==raw.encode()
        act(f,'reset')
        act(f,'close')
        assert p.evaluate('k=>localStorage.getItem(k)',KEY)==raw
        act(f,'reset')
        act(f,'reset-confirm')
        f.locator('.hero').wait_for()
        assert p.evaluate("""k=>!JSON.parse(localStorage.getItem(k)).academic.rows.length &&
          localStorage.getItem('astu.ams.offline.v1.example')==='preserve' &&
          localStorage.getItem('astu.ams.offline.eval.sample.R01')==='[]'""",KEY)
    print('PASS Damaged samples exported verbatim, cancel preserved them and reset was isolated')
    logout(p,f)
    p.reload()
    p.evaluate("""k=>{const read=Storage.prototype.getItem;
        Storage.prototype.getItem=function(name){if(name===k)throw Error('Denied');return read.call(this,name)}
    }""",KEY)
    f=login(p,'R01')
    expect(f.locator('.problem-panel')).to_contain_text('could not read')
    assert not f.locator('[data-act=export-damaged]').count()
    p.close()
    p=browser.new_page(offline=True)
    p.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('Blocked')}})")
    p.goto(URL)
    f=login(p,'S01')
    act(f,'course:CSE210')
    act(f,'commit')
    expect(f.locator('.saved-notice')).to_contain_text('This tab only')
    act(f,'go:support')
    f.locator('#support-page [data-support=create]').wait_for()
    expect(p.locator('#session-only')).to_be_visible()
    p.close()
    p=browser.new_page(offline=True)
    p.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw Error('Blocked')}})")
    p.goto(URL)
    f=login(p,'S01')
    f.locator('.hero').wait_for()
    p.reload()
    expect(p.locator('#user-id')).to_be_visible()
    p.close()
    print('PASS Read errors and temporary sessions remain distinct')


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        try:
            run(browser)
        finally:
            browser.close()
