"""Exercise a new installation or the exact exported HTML in a clean browser."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from contextlib import contextmanager

from playwright.sync_api import sync_playwright, expect
from qa import TEST_PASSWORD

ROOT=Path(__file__).resolve().parent

@contextmanager
def fresh_server():
    with TemporaryDirectory() as tmp:
        proc=subprocess.Popen([sys.executable,'-B',str(ROOT/'app.py'),'--port','0','--data-dir',tmp],
                              stdout=subprocess.PIPE,text=True)
        try:
            url=proc.stdout.readline().strip()
            assert url.startswith('http://127.0.0.1:')
            yield url
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(10)
            proc.stdout.close()


def run(browser,url,offline,simulate):
    ctx=browser.new_context(viewport={'width':1440,'height':920},offline=offline,reduced_motion='reduce')
    p=ctx.new_page()
    p.set_default_timeout(20000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)[:250]))
    if simulate:
        url='http://127.0.0.1:19725/test'
        p.route(url,lambda r:r.fulfill(body=(ROOT/'AMS-Standalone.html').read_bytes(),content_type='text/html; charset=utf-8'))
    if offline:
        p.on('request',lambda r:errors.append(r.url[:120]) if r.url.startswith('http') and r.url!=url else None)
    p.goto(url)
    assert p.locator('link[rel=icon]').evaluate("""async link=>{
        const img=new Image();
        img.src=link.href;
        await img.decode();
        const canvas=document.createElement('canvas');
        canvas.width=canvas.height=32;
        const ctx=canvas.getContext('2d');
        ctx.drawImage(img,0,0,32,32);
        const pixel=(x,y)=>ctx.getImageData(x,y,1,1).data;
        const rim=pixel(16,1);
        return link.type==='image/svg+xml' && link.href.startsWith('data:image/svg+xml') &&
            [[0,0],[31,0],[0,31],[31,31]].every(([x,y])=>pixel(x,y)[3]===0) &&
            pixel(16,16)[3]===255 && rim[0]>rim[1] && rim[3]>220;
    }"""), 'The tab icon needs transparent corners and a visible ASTU emblem.'
    f=p.frame_locator('#portal')
    def act(key):
        f.locator('[data-act="'+key+'"]:visible').first.click()
    def badges(module,count):
        expect(f.locator('#side [data-act="go:'+module+'"] .nav-count')).to_have_count(count)
    def account(key):
        target=p if p.locator('#account[open]').count() else f
        target.locator('[data-account="'+key+'"]:visible').first.click()
        if key in ('profile','password'):
            expect(f.locator('main #account-page')).to_have_attribute('data-view',key)
            expect(p.locator('#portal')).to_be_visible()
            expect(f.locator('header')).to_be_visible()
            expect(f.locator('dialog[open]')).to_have_count(0)
            assert f.locator('html').evaluate('root=>root.scrollWidth<=root.clientWidth+2')
            expect(p.locator('dialog[open]')).to_have_count(0)
            assert p.url.endswith('#'+key)
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    def sign(who,passwd=None,home='.hero'):
        p.fill('#user-id',who)
        p.fill('#entry-key',passwd or password)
        p.click('#submit-login')
        f.locator(home).first.wait_for()
        expect(f.locator('.identity-label')).to_contain_text(who)
    def logout():
        act('identity')
        account('logout')
        account('confirm')
        p.locator('#user-id').wait_for()
        assert not p.locator('#portal').count() and not p.input_value('#entry-key')
    def commit():
        expect(f.locator('main section#pop')).to_be_visible()
        expect(f.locator('dialog[open]')).to_have_count(0)
        act('commit')
        f.locator('.saved-notice').wait_for()
    def mark(value):
        act('mark:S01-CSE210')
        f.locator('#mark').fill(value)
        act('identity')
        account('profile')
        expect(f.locator('#mark')).to_be_hidden()
        account('back')
        expect(f.locator('main #mark')).to_have_value(value)
        act('go:dashboard')
        expect(f.locator('main #leave-title')).to_be_visible()
        act('keep-editing')
        expect(f.locator('main #mark')).to_have_value(value)
        f.locator('[form=mark-form]').click()
        commit()
    password='AMSdemo7' if offline else TEST_PASSWORD
    p.locator('#entry').wait_for()
    assert not p.locator('[data-demo],#demo-picker,#sign-modes').count()
    if not offline:
        assert 'AMSdemo7' not in p.content()
    expect(p.locator('#auth-title')).to_have_text('Sign in' if offline else 'Set up local accounts')
    for width in (360,768,1440):
        p.set_viewport_size(dict(width=width,height=850))
        box=p.locator('#appearance').bounding_box()
        assert 0<=width-box['x']-box['width']<=24 and 0<=box['y']<=24
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    p.click('#appearance')
    expect(p.locator('html')).to_have_attribute('data-theme','light')
    p.click('#appearance')
    if not offline:
        p.locator('#confirm-key').wait_for()
        p.fill('#entry-key',password)
        p.fill('#confirm-key','mismatch')
        p.click('#submit-login')
        expect(p.locator('#login-error')).to_contain_text('match')
        p.fill('#confirm-key',password)
        p.click('#submit-login')
        expect(p.locator('#hint')).to_contain_text('Accounts created',timeout=20000)
        print('PASS Clean setup with matching confirmation required')
    assert not p.locator('#cover,.campus').count()
    expect(p.locator('#auth-title')).to_be_hidden()
    expect(p.locator('#auth-copy')).to_be_hidden()
    assert p.locator('#access-logo').evaluate('img=>img.naturalWidth>0 && img.src===document.querySelector("link[rel=icon]").href')
    if offline:
        expect(p.locator('#login-shortcuts')).to_be_visible()
        p.click('#login-shortcuts summary')
        expect(p.locator('#shortcut-list button')).to_have_count(5)
        p.click('[data-login-id=S01]')
        f.locator('.hero').wait_for()
        logout()
    else:
        expect(p.locator('#login-shortcuts')).to_be_hidden()
    p.fill('#user-id','S01')
    p.fill('#entry-key','invalid')
    p.click('#submit-login')
    p.locator('#login-error').wait_for()
    assert not p.locator('#portal').count()
    print('PASS Incorrect login refused and favicon embedded')
    sign('S01')
    act('identity')
    account('profile')
    expect(f.locator('#account-content')).to_contain_text('Hana Bekele')
    expect(f.locator('#account-links')).to_have_count(0)
    act('identity')
    expect(p.locator('#account .option')).to_have_text(['Profile','Change password','Log out'])
    account('password')
    expect(f.locator('#account-content .who')).to_have_count(0)
    p.go_back()
    expect(f.locator('#account-title')).to_have_text('Profile')
    p.go_back()
    expect(f.locator('main .hero')).to_be_visible()
    act('theme')
    act('collapse')
    expect(f.locator('html')).to_have_attribute('data-theme','light')
    expect(f.locator('#shell')).to_have_class('compact')
    f.locator('header [data-act=refresh]').click()
    f.locator('.hero').wait_for()
    act('go:tasks')
    act('preference')
    logout()
    sign('S01',home='.task-title')
    expect(f.locator('html')).to_have_attribute('data-theme','light')
    act('preference')
    act('collapse')
    act('go:dashboard')
    act('dataset')
    assert f.locator('[data-act=reset]').count()==0
    act('close')
    print('PASS Profile, refresh, theme, preferred start page, sidebar and logout')
    act('course:CSE210')
    commit()
    act('go:adddrop')
    if offline:
        expect(f.locator('[data-act="registry:drop:CSE210"]')).to_be_visible()
    else:
        expect(f.locator('main')).to_contain_text('The Registrar must set an add/drop deadline')
    logout()
    sign('I01')
    expect(f.locator('html')).to_have_attribute('data-theme','dark')
    if not offline:
        p.goto(url+'/?actor=R01')
        f.locator('.hero').wait_for()
        expect(f.locator('.identity-label')).to_contain_text('I01')
    badges('marks',1)
    badges('tasks',0)
    mark('78')
    badges('marks',0)
    logout()
    sign('R01')
    badges('review',1 if offline else 0)
    act('review:S01-CSE210')
    act('return')
    f.locator('#reason').fill('Please check the laboratory total.')
    f.locator('[form=return-form]').click()
    commit()
    badges('returned',0)
    logout()
    sign('I01')
    badges('returned',1)
    mark('82')
    badges('returned',0)
    logout()
    if not offline:
        sign('H01')
        badges('approvals',1)
        act('go:approvals')
        act('result:S01-CSE210')
        f.locator('#result-decision').select_option('Approved')
        f.locator('#result-note').fill('Revised result confirmed')
        f.locator('#save').click()
        expect(f.locator('#editor')).to_be_hidden()
        logout()
    sign('R01')
    badges('review',1)
    act('review:S01-CSE210')
    act('publish')
    commit()
    badges('review',0)
    logout()
    sign('S01')
    act('course:CSE210')
    expect(f.locator('#pop')).to_contain_text('82 / 100')
    act('close')
    print('PASS Account transitions through registration, return, v4 publication and 82')
    expect(f.locator('#side [data-act="go:rules"],#side [data-act=cases],#side [data-act=guide],#side [data-act=evaluation]')).to_have_count(0)
    act('go:support')
    f.locator('[data-support=create]').click()
    expect(f.locator('html')).to_have_attribute('data-theme','light')
    expect(f.locator('#side')).to_be_visible()
    expect(f.locator('#export,[data-tab]')).to_have_count(0)
    for key in ['title','message']:
        f.locator('[name="'+key+'"]').fill('Check '+key)
    act('identity')
    account('password')
    account('cancel')
    expect(f.locator('[name=title]')).to_have_value('Check title')
    f.locator('[form=support-form]').click()
    expect(f.locator('#support-page .report-status')).to_contain_text('sent.')
    expect(f.locator('#support-page')).to_contain_text('Check title')
    act('go:dashboard')
    f.locator('.hero').wait_for()
    print('PASS In-portal support, account access, draft preservation and request history')
    logout()
    for who,width in [('S02',360),('I02',390),('R01',768)]:
        p.set_viewport_size(dict(width=width,height=850))
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
        sign(who)
        assert f.locator('html').evaluate('x=>x.scrollWidth<=x.ownerDocument.defaultView.innerWidth+2')
        if who=='S02':
            assert '82 / 100' not in f.locator('body').inner_text()
        act('identity')
        account('profile')
        expect(f.locator('#account-content')).to_contain_text(who)
        account('back')
        logout()
    print('PASS Mobile sign-in and account menu at 360, 390 and 768 pixels. All five users exercised.')
    p.set_viewport_size(dict(width=1440,height=920))
    sign('R01')
    act('dataset')
    act('mode:example')
    f.locator('.example-strip').wait_for()
    f.locator('.hero').wait_for()
    if not offline:
        p.reload()
        f.locator('.example-strip').wait_for()
        f.locator('.hero').wait_for()
        expect(f.locator('.identity-label')).to_contain_text('R01')
    act('mode:term')
    f.locator('.hero').wait_for()
    act('dataset')
    act('reset')
    act('reset-confirm')
    f.locator('.hero').wait_for()
    expect(f.locator('.identity-label')).to_contain_text('R01')
    print('PASS Isolated examples, operator-only reset and retained Registrar identity')
    act('identity')
    account('password')
    new=password+'x'
    f.locator('#pw-current').fill(password)
    f.locator('#pw-new').fill(new)
    f.locator('#pw-repeat').fill(new)
    f.locator('[form=password-change]').click()
    p.locator('#user-id').wait_for()
    sign('R01',new)
    print('PASS Password change signs out and the new password works')
    logout()
    p.reload()
    p.locator('#user-id').wait_for()
    assert not p.locator('#portal').count()
    assert not errors,errors
    print('PASS Reload after logout. No page errors or unexpected offline network access.')
    ctx.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['server','file','isolated'])
    parser.add_argument('--browser',choices=['firefox','chromium'],default='chromium')
    args=parser.parse_args()
    with sync_playwright() as pw:
        kwargs={} if args.browser=='firefox' else {'executable_path':os.getenv('CHROMIUM_PATH') or shutil.which('chromium')}
        browser=getattr(pw,args.browser).launch(**kwargs)
        print(args.mode,args.browser,browser.version)
        try:
            if args.mode=='server':
                with fresh_server() as address:
                    run(browser,address,False,False)
            else:
                run(browser,(ROOT/'AMS-Standalone.html').as_uri(),True,args.mode=='isolated')
        finally:
            browser.close()
