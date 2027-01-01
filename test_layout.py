"""Responsive smoke test of all role pages with real sessions and assigned examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import os
from playwright.sync_api import sync_playwright
from verify import running
from qa import TEST_PASSWORD

with TemporaryDirectory() as db, running(Path(db)) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
    errors=[]
    total=0
    for actor,count in [('S01',5),('S02',5),('I01',7),('I02',7),('R01',6),('A01',3),('H01',7),('H02',7)]:
        page=browser.new_page(reduced_motion='reduce',viewport={'width':1440,'height':950})
        page.on('pageerror',lambda err:errors.append(str(err)[:180]))
        page.goto(url)
        page.fill('#user-id',actor)
        page.fill('#entry-key',TEST_PASSWORD)
        page.click('#submit-login')
        frame=page.frame_locator('#portal')
        frame.locator('.hero').wait_for()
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
