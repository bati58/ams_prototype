"""Responsive smoke test of all role pages with real sessions and assigned examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import os
from playwright.sync_api import sync_playwright
from verify import running
from qa import TEST_PASSWORD

# Exercise the mobile navigation and forms before switching to the worked
# example, which omits several of these modules.
phone_pages={
    'S01':('courses','.refine','#list-order'),
    'I01':('assessments','[data-act="components:CSE210"]','#registry-form input, #score-form input'),
    'R01':('students',None,'#student-search'),
    'A01':('accounts',None,'#role-filter'),
    'H01':('offerings',None,'#filter'),
}

def phone_check(page,frame,actor):
    module,action,field=phone_pages[actor]
    page.set_viewport_size(dict(width=320,height=568))
    frame.locator('header [data-act=drawer]').tap()
    drawer=frame.locator('#navigation')
    assert drawer.locator('[data-act=refresh]:visible').count()==1
    drawer.locator('[data-act="go:'+module+'"]').tap()
    if action:
        frame.locator('main '+action).first.tap()
    frame.locator(field).first.wait_for()
    for width,height in ((320,568),(568,320),(768,1024)):
        page.set_viewport_size(dict(width=width,height=height))
        assert frame.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(actor,width)
        assert frame.locator('header strong').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(actor,width)
        assert frame.locator('main :is(input,select,textarea):visible').evaluate_all(
            'fields=>fields.every(e=>parseFloat(getComputedStyle(e).fontSize)>=16)'),(actor,width)
    page.set_viewport_size(dict(width=390,height=844))
    frame.locator('.dock [data-act="go:dashboard"]').tap()
    frame.locator('.hero').wait_for()
    page.set_viewport_size(dict(width=820,height=360))
    assert frame.locator('.bar-context:visible,.hero-context:visible').count()==1,actor
    page.set_viewport_size(dict(width=1440,height=950))

with TemporaryDirectory() as db, running(Path(db)) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
    errors=[]
    total=0
    for actor,count in [('S01',5),('S02',5),('I01',7),('I02',7),('R01',6),('A01',3),('H01',7),('H02',7)]:
        page=browser.new_page(reduced_motion='reduce',has_touch=actor in phone_pages,viewport={'width':1440,'height':950})
        page.on('pageerror',lambda err:errors.append(str(err)[:180]))
        page.goto(url)
        page.fill('#user-id',actor)
        page.fill('#entry-key',TEST_PASSWORD)
        page.click('#submit-login')
        frame=page.frame_locator('#portal')
        frame.locator('.hero').wait_for()
        if actor in phone_pages:
            phone_check(page,frame,actor)
            print('PASS',actor,'touch navigation, form sizing and rotation',flush=True)
        if actor[0] in ('S','R','I'):
            extra={'S':6,'I':4,'R':8}[actor[0]]
            assert frame.locator('#side nav [data-act]').count()==count+extra
        if actor[0] not in ('A','H'):
            frame.locator('#side [data-act=dataset]').click()
            frame.locator('[data-act="mode:example"]').click()
            frame.locator('.example-strip').wait_for()
            frame.locator('.hero').wait_for()
        widths=(320,360,390,768,960,1101,1280,1440)
        for width in widths:
            page.set_viewport_size(dict(width=width,height=880))
            report=frame.locator('body').evaluate("""async body=>{
              const doc=body.ownerDocument, win=doc.defaultView;
              const keys=[...doc.querySelectorAll('#side nav [data-act]')].map(b=>b.dataset.act);
              const seen=[];
              for(const mode of ['dark','light']){
                if(doc.documentElement.dataset.theme!==mode)doc.querySelector('[data-act=theme]').click();
                for(const key of keys){
                  doc.querySelector('#side [data-act="'+key+'"]').click();
                  const main=doc.querySelector('#main');
                  if(key==='go:dashboard' && [...main.querySelectorAll('.hero-actions button')].some(b=>!b.offsetWidth)){
                    throw Error('Hidden dashboard action at '+win.innerWidth);
                  }
                  const actual=doc.documentElement.scrollWidth;
                  const title=doc.querySelector('header strong');
                  if(win.innerWidth>=720 && title.scrollWidth>title.clientWidth+1){
                    throw Error('Clipped page title at '+win.innerWidth+' on '+key);
                  }
                  const identity=doc.querySelector('#identity .identity-label b');
                  if(identity.scrollWidth>identity.clientWidth+1){
                    throw Error('Clipped account identifier at '+win.innerWidth+' on '+key);
                  }
                  if(!main.querySelector('h1') || actual>win.innerWidth+2 || !doc.querySelector('#side [aria-current=page]')){
                    throw Error(mode+' '+key+' exceeded width or failed to render, width '+actual);
                  }
                  seen.push(key);
                }
              }
              return seen;
            }""")
            assert len(report)==2*count
            total+=len(report)
        print('PASS',actor,count,'primary pages,',len(widths),'widths, both themes',flush=True)
        page.close()
    assert not errors,errors
    print('PASS',total,'page, identity, width and theme combinations')
    browser.close()
