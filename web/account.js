// Shared account shell. The builder supplies either the local server or browser transport.
(() => {
  'use strict';
  const ns = offline?'astu.ams.offline.v1.':'astu.ams.portal.v2.';
  const mem = new Map();
  let frame=null, user=null, trigger=null, signTheme='dark', toastTimer;
  const el=id=>document.getElementById(id);
  const panel=el('account');
  // Share the embedded emblem across the login, loading screens and portal navigation.
  const emblem=document.querySelector('link[rel="icon"]').href;
  el('access-logo').src=emblem;
  let store = null;
  // A full but readable store must never silently turn into a temporary one.
  try { store = window.localStorage || null; } catch {}
  function notify(text){
    clearTimeout(toastTimer);
    el('notify').textContent=text;
    toastTimer=setTimeout(()=>el('notify').textContent='',3100);
  }
  function status(){if(!store)notify(offline?'Changes are temporary in this browser.':'Preferences are temporary in this browser.');}
  const uid=()=>Date.now().toString(36)+'-'+Math.random().toString(36).slice(2)+'-'+Math.random().toString(36).slice(2);
  // Load exactly one transport for this build.
  let upgrading=false, resetToken='', serverProfile=null;
  const currentProfile=()=>user?(serverProfile||Model.people[user]):null;
  const management=()=>['Administrator','Head of Department'].includes(currentProfile()?.role);
  /* TRANSPORT */
  const temporary = new Map();
  const notes = {
    getItem(key) { if(store)try{return store.getItem(key)}catch{} return temporary.get(key)||null; },
    setItem(key,value) { temporary.set(key,value); if(store)try{store.setItem(key,value);return}catch{} throw Error('Temporary records only'); }
  };
  const art={
    arrow:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
    light:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
    dark:'<path d="M21 13a9 9 0 1 1-10-10 8 8 0 0 0 10 10Z"/>',
    eye:'<path d="M2 12Q12-3 22 12 12 27 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    person:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 7 0 0 1 16 0"/>',
    logout:'<path d="M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5m0-8h11m-5-5 5 5-5 5"/>',
    lock:'<rect x="4" y="10" width="16" height="12" rx="3"/><path d="M7 10V7a5 5 0 0 1 10 0v3m-5 5v2"/>'
  };
  const icon=(key,extra='')=>'<svg aria-hidden="true" class="glyph" viewBox="0 0 24 24">'+art[key]+extra+'</svg>';
  const clean=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const accountKey=()=>ns+'settings.'+user;
  function prefs(){
    let object={};
    if(user)try{object=JSON.parse(notes.getItem(accountKey())||'{}')||{}}catch{}
    return {theme:['light','dark'].includes(object.theme)?object.theme:signTheme,home:object.home==='tasks'?'tasks':'dashboard',compact:object.compact===true};
  }
  function savePrefs(changes){
    if(!user)return;
    const next={...prefs(),...changes};
    let saved=true;
    try{notes.setItem(accountKey(),JSON.stringify(next))}catch{saved=false}
    document.documentElement.dataset.theme=next.theme;
    if(frame?.contentDocument)frame.contentDocument.documentElement.dataset.theme=next.theme;
    return saved;
  }
  function themeControl(){
    document.documentElement.dataset.theme=signTheme;
    const target=signTheme==='dark'?'light':'dark';
    el('appearance').innerHTML=icon(target);
    el('appearance').setAttribute('aria-label','Use '+target+' theme');
  }
  el('appearance').onclick=()=>{signTheme=signTheme==='dark'?'light':'dark';themeControl()};
  function showPassword(on){
    el('entry-key').type=on?'text':'password';
    el('reveal').setAttribute('aria-label',on?'Hide password':'Show password');
    el('reveal').innerHTML=icon('eye',on?'<path d="M4 4l16 16"/>':'');
  }
  el('reveal').onclick=()=>showPassword(el('entry-key').type==='password');
  function clearError(){
    el('login-error').textContent='';
    el('hint').textContent='';
    for(const id of ['user-id','entry-key','confirm-key','upgrade-key'])el(id).removeAttribute('aria-invalid');
  }
  el('signin').oninput=clearError;
  function loginError(message,id){
    el('login-error').textContent=message;
    el(id).setAttribute('aria-invalid','true');
    el(id).focus();
  }
  /* SESSION */
  /* AUTH */
  function enter(id,last=null){
    el('signin').reset();showPassword(false);
    user=id;
    el('entry').hidden=true;
    document.documentElement.dataset.theme=prefs().theme;
    if(offline&&!store){
      const warning=document.createElement('div');
      warning.id='session-only';warning.role='status';
      warning.textContent='Temporary session · Changes disappear when you reload or close this tab.';
      document.body.appendChild(warning);
    }
    frame=document.createElement('iframe');
    frame.id='portal';frame.title='AMS · '+currentProfile().role+' portal';
    frame.onload=()=>{
      if(!user||!frame)return;
      const d=frame.contentDocument;
      if(d){
        attachActivity(d);
        d.documentElement.dataset.theme=prefs().theme;
        syncAccountPage();
        if(!accountPage)d.getElementById('main')?.focus({preventScroll:true});
      }
    };
    document.body.appendChild(frame);
    const requested=offline?'index.html':location.pathname.split('/').at(-1);
    startActivity(last);
    if(!tab)return;
    const {page,dataset,section}=tab;
    open(requested==='support.html'&&!last?'support.html':'index.html',new URLSearchParams({page,dataset,section}));
    syncAccountPage();
    status();
  };
  function open(name,query=''){
    if(!user||!frame||!['index.html','support.html'].includes(name))return;
    if(accountPage)clearAccountPage();
    const q=new URLSearchParams(query);
    // Old support bookmarks now open the module within the signed-in portal.
    if(name==='support.html')q.set('page','support');
    name=management()?'management.html':'index.html';
    q.set('actor',user);
    q.set('dataset',q.get('dataset')==='example'?'example':'sample');
    window.amsPortable.page=name;
    window.amsPortable.search=q.toString();
    document.title=currentProfile().role+' portal'+' · AMS';
    frame.srcdoc=documents[name].replaceAll('assets/astu-emblem.png',emblem);
  }
  function close(){
    if(panel.open)panel.close();
    panel.replaceChildren();
    if(trigger?.isConnected){
      trigger.setAttribute('aria-expanded','false');
      trigger.focus({preventScroll:true});
    }
    trigger=null;
  }
  function leave(reason="You have logged out."){
    endActivity();
    user=null;serverProfile=null;close();
    clearAccountPage();
    el('session-only')?.remove();
    if(frame)frame.remove();
    frame=null;
    window.amsPortable.search='';
    window.amsPortable.page='';
    document.title='Sign in · AMS';
    el('entry').hidden=false;
    el('signin').reset();
    el('notify').textContent='';
    clearError();themeControl();showPassword(false);
    if(offline)refreshDemoActors();
    el('login-shortcuts').open=false;
    el('hint').textContent=reason;
    el('user-id').focus();
  }
  function identity(){
    const p=currentProfile();
    return '<div class="who"><b class="portrait '+user[0]+'">'+clean(p.name.split(/\s+/).slice(0,2).map(x=>x[0]).join(''))+'</b><span><strong>'+clean(p.name)+'</strong><small>'+p.role+' · '+user+'</small></span></div>';
  }
  function menu(button){
    if(!user||!button)return;
    trigger=button;
    const r=trigger.getBoundingClientRect();
    const off=frame.getBoundingClientRect();
    panel.style.setProperty('--menu-y',Math.max(8,Math.min(innerHeight-270,off.top+r.bottom+6))+'px');
    panel.style.setProperty('--menu-x',Math.max(12,innerWidth-(off.left+r.right))+'px');
    panel.className='menu';
    panel.innerHTML='<div id="panel-title">'+identity()+'</div>'+
      [...accountPages,['logout','logout','Log out']].map(([id,i,label])=>'<button type="button" class="option" data-account="'+id+'">'+icon(i)+label+'</button>').join('');
    trigger.setAttribute('aria-expanded','true');
    if(!panel.open)panel.showModal();
    panel.querySelector('button').focus();
  }
  /* ACCOUNT_PAGES */
  function openAccount(action,source){
    if(!user||!accountPages.some(([key])=>key===action))return;
    returnFocus=source;
    close();
    if(location.hash==='#'+action)field('account-title').focus();
    else location.hash=action;
  }
  function confirmLogout(){
    panel.innerHTML='<div id="panel-title">'+identity()+'</div>'+
      '<p class="muted">Log out of AMS? Any unsaved entries will be lost.</p>'+
      '<div class="menu-actions"><button class="secondary" data-account="cancel">Cancel</button>'+
      '<button class="danger" data-account="confirm">Log out</button></div>';
    panel.querySelector('button').focus();
  }
  panel.addEventListener('click',e=>{
    if(!user)return;
    if(e.target===panel){
      const r=panel.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();
      return;
    }
    const action=e.target.closest('[data-account]')?.dataset.account;
    if(accountPages.some(([key])=>key===action))openAccount(action,trigger);
    if(action==='cancel')close();
    if(action==='logout')confirmLogout();
    if(action==='confirm')signOut();
  });
  panel.addEventListener('cancel',e=>{e.preventDefault();close()});
  panel.addEventListener('keydown',e=>{
    if(!panel.classList.contains('menu')||!['ArrowUp','ArrowDown','Home','End'].includes(e.key))return;
    e.preventDefault();
    const buttons=[...panel.querySelectorAll('button')];
    const i=buttons.indexOf(document.activeElement);
    buttons[e.key==='Home'?0:e.key==='End'?buttons.length-1:(i+(e.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length].focus();
  });
  window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()});
  window.amsPortable={offline,sessionOnly:offline&&!store,recovery:offline?recovery:null,uid,api,rememberPage,open,menu,backToPortal,prefs,savePrefs,who:currentProfile};
  themeControl();showPassword(false);
  boot();
})();
