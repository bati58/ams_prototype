"""Rehearse all five roles in disposable browser contexts. WebKit is a proxy for Safari."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright,expect
from verify import running


def scan(frame,results,key):
    import axe_playwright_python
    axe=Path(axe_playwright_python.__file__).parent/'axe.min.js'
    frame.evaluate(axe.read_text(encoding='utf-8'))
    findings=frame.evaluate("""async () => {
        const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
        return r.violations.map(v=>({id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target.join(' ')),
          sample:v.nodes[0].failureSummary}));
    }""")
    results[key]=findings
    if findings:
        print('REVIEW',key,[(x['id'],len(x['targets']),x['targets'][0]) for x in findings])


def rehearse(browser,url,audit):
    findings={} if audit else None
    errors=[]
    def sign(actor):
        page=browser.new_page(viewport=dict(width=360,height=840),reduced_motion='reduce')
        page.set_default_timeout(18000)
        page.on('pageerror',lambda e:errors.append(str(e)[:130]))
        page.goto(url)
        page.locator('#login-shortcuts summary').wait_for()
        if audit and actor=='S01':
            scan(page.main_frame,findings,'login')
        page.locator('#login-shortcuts summary').press('Enter')
        page.locator('[data-login-id="'+actor+'"]').press('Enter')
        f=page.frame_locator('#portal')
        f.locator('.hero').wait_for()
        expect(f.locator('#identity')).to_contain_text(actor)
        check_width(f)
        if audit:
            scan(page.locator('#portal').element_handle().content_frame(),findings,actor)
        return page,f

    def check_width(f):
        assert f.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1')

    def act(key):
        target=f.locator('[data-act="'+key+'"]:visible').first
        target.wait_for()
        target.press('Enter')

    def navigate(page):
        act('drawer')
        f.locator('#navigation[open] [data-act="go:'+page+'"]').press('Enter')
        expect(f.locator('#navigation')).to_be_hidden()
        expect(f.locator('header strong')).to_have_attribute('data-module',{'approvals':'Result approvals','transcript':'My transcript'}[page])

    def commit():
        act('commit')
        f.locator('.saved-notice').wait_for()

    def form(key):
        check_width(f)
        if audit:
            scan(p.locator('#portal').element_handle().content_frame(),findings,key)
    p,f=sign('S01')
    act('course:CSE210')
    form('registration')
    commit()
    p.close()
    p,f=sign('I01')
    act('mark:S01-CSE210')
    f.locator('#mark').fill('82')
    form('mark')
    f.locator('[form=mark-form]').press('Enter')
    commit()
    p.close()
    p,f=sign('H01')
    navigate('approvals')
    act('result:S01-CSE210')
    f.locator('#result-decision').select_option('Approved')
    f.locator('#result-note').fill('Reviewed')
    form('approval')
    f.locator('#save').press('Enter')
    expect(f.locator('#editor')).to_be_hidden()
    p.close()
    p,f=sign('R01')
    act('review:S01-CSE210')
    form('release')
    act('publish')
    commit()
    p.close()
    p,f=sign('A01')
    f.locator('.hero #add').press('Enter')
    f.locator('#account-id').wait_for()
    form('account')
    p.close()
    p,f=sign('S01')
    navigate('transcript')
    expect(f.locator('#report-page tbody')).to_contain_text('82')
    form('transcript')
    p.set_viewport_size(dict(width=1280,height=900))
    act('theme')
    f.locator('#report-page tbody').wait_for()
    form('second-theme')
    # 1280 CSS pixels at 200% zoom has a 640 CSS pixel layout viewport.
    p.set_viewport_size(dict(width=640,height=450))
    check_width(f)
    p.close()
    assert not errors,errors
    return findings


def run(name,folder,audit):
    with sync_playwright() as pw,running(folder,actors=True) as url:
        browser=(pw.chromium.launch(channel=name) if name in ('chrome','msedge') else
                 getattr(pw,name).launch())
        try:
            result=dict(engine=name,version=browser.version)
            print(name,browser.version,flush=True)
            result['violations']=rehearse(browser,url,audit)
            print('PASS Five actors, keyboard activation, publication, transcript and reflow',name,flush=True)
            return result
        finally:
            browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('browsers',nargs='+',choices=['chrome','msedge','firefox','webkit','chromium'])
    parser.add_argument('--axe',action='store_true',help='Scan the first browser with axe-core')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as temp:
        output=[run(name,Path(temp)/name,args.axe and i==0) for i,name in enumerate(args.browsers)]
    if args.output:
        args.output.write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    if any(any((result['violations'] or {}).values()) for result in output):
        raise SystemExit('Review automated accessibility findings')
