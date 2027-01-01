// Shared visual components for all five authenticated roles and the offline academic portal.
window.PortalUI=(()=>{
'use strict';
const esc = text=>String(text??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon=(key,size=19)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[key]}</svg>`;
const pill=(text,color='blue')=>`<span class="pill ${color}">${esc(text)}</span>`;
const square=(ic,tone='blue')=>`<span class="square ${tone}">${icon(ic,22)}</span>`;
const button=(act,lab,cl='btn',attrs='')=>`<button type="button" class="${cl}" data-act="${esc(act)}" ${attrs}>${lab}</button>`;
const link=(act,text)=>button(act,text+icon('ArrowRight',16),'text-link');
const empty=(ic,title,desc,action='')=>`<div class="empty">${square(ic)}<h3>${title}</h3><p>${desc}</p>${action}</div>`;
const panel=(title,act,body,cl='')=>`<section class="panel ${cl}"><div class="panel-head"><h2>${title}</h2>${act}</div>${body}</section>`;
// The scrollable portion is separate from the permanent brand and university footer.
const emblem=document.querySelector('link[rel="icon"]').href;
const folded=new Set();
let currentModule='',drawerScroll=0;
const groupIcons={Academics:'GraduationCap',Teaching:'BookOpen',Assessment:'NotebookPen',
  'Academic review':'ClipboardCheck',Records:'FolderOpen','Student records':'UserRound',
  Administration:'ShieldCheck',Department:'Building2'};
function groupMenu(label,links){
 return '<div class="nav-group"><button type="button" class="nav-btn group-toggle" data-group="'+esc(label)+
   '" aria-expanded="'+!folded.has(label)+'">'+icon(groupIcons[label]||'Layers',18)+'<span>'+esc(label)+
   '</span>'+icon('ChevronDown',16)+'</button><div class="nav-children">'+links+'</div></div>';
}
const queueLabels={marks:'Awaiting mark entry',returned:'Corrections required',review:'Ready for Registrar review',
  requests:'Registrations awaiting a decision',approvals:'Results awaiting approval',corrections:'Pending record corrections'};
function sidebar(pages,groups,page,counts,utilities){
 function item(id){
   const [ic,l]=pages[id];
   const count=counts[id],label=queueLabels[id];
   const badge=label&&count>0?' <b class="nav-count" title="'+label+'"><span class="sr-only">'+label+' </span>'+count+'</b>':'';
   return button('go:'+id,icon(ic,18)+'<span>'+esc(l)+'</span>'+badge,'nav-btn',
     id===page?'data-module-current':'');
 }
 const sections=groups.map(([label,...ids])=>{
   if(currentModule!==page&&ids.includes(page))folded.delete(label);
   const links=ids.map(item).join('');
   return label==='Overview'||ids.length===1?'<div class="nav-heading">'+esc(label)+'</div>'+links:groupMenu(label,links);
 });
 currentModule=page;
 return `<div class="brand"><img width="39" height="39" src="${emblem}" alt=""><div><strong>AMS</strong><small>Academic portal</small></div></div>
    <div class="nav-scroll"><nav aria-label="Primary">${sections.join('')}</nav>
    <div class="utilities">${utilities}</div></div>
    <div class="school">${icon('Landmark',23)}<div><strong>ASTU</strong><small>Adama Science and Technology University</small></div></div>`;
}
document.addEventListener('click',e=>{
 const toggle=e.target.closest('[data-group]');
 if(!toggle)return;
 const group=toggle.dataset.group;
 if(folded.has(group))folded.delete(group);
 else folded.add(group);
 for(const control of document.querySelectorAll('.group-toggle')){
   if(control.dataset.group===group)control.setAttribute('aria-expanded',String(!folded.has(group)));
 }
});
function dock(pages,page,items){
 const links=items.map(([id,label])=>button('go:'+id,icon(pages[id][0],19)+label,'dock-btn',page===id?'data-module-current':'')).join('');
 return `<nav class="dock" aria-label="Quick navigation">${links}${button('more',icon('Menu',19)+'More','dock-btn','aria-label="More pages"')}</nav>`;
}
function roleLabel(role){
  const shortRole={'Administrator':'Admin','Head of Department':'HoD'}[role];
  return shortRole?'<span class="full-role">'+esc(role)+'</span><span class="short-role">'+shortRole+'</span>':esc(role);
}
// Keep the module mounted under a task or account page so lists and drafts survive.
const actionPage=document.createElement('section');
actionPage.id='pop';
actionPage.hidden=true;
actionPage.setAttribute('aria-labelledby','pop-title');
const drawer=document.getElementById('navigation');
let origin=null;
function updateHeading(){
  const label=document.querySelector('.head-left strong');
  if(!label)return;
  const current=document.getElementById('account-title')||document.getElementById('leave-title')||document.getElementById('pop-title');
  for(const item of document.querySelectorAll('#shell [data-module-current]')){
    if(current)item.removeAttribute('aria-current');
    else item.setAttribute('aria-current','page');
  }
  label.textContent=current?.textContent||label.dataset.module;
}
function openAction(title,content,footer='',style=''){
  if(actionPage.hidden)origin={focus:document.activeElement,top:window.scrollY};
  const back=button('close',icon('ArrowLeft',19)+'Back','text-link action-back');
  actionPage.className=style;
  actionPage.innerHTML=back+'<h1 tabindex="-1" id="pop-title">'+title+'</h1>'+
    '<div class="panel action-content"><div class="dialog-body">'+content+'</div><div id="error" role="alert"></div>'+
    (footer?'<div class="dialog-foot">'+footer+'</div>':'')+'</div>';
  document.getElementById('module-view').hidden=true;
  actionPage.hidden=false;
  updateHeading();
  window.scrollTo(0,0);
  const first=actionPage.querySelector('input:not([readonly]),textarea,[data-current],#copy')||document.getElementById('pop-title');
  first.focus({preventScroll:true});
  if(first.matches('input,textarea'))first.scrollIntoView({block:'nearest'});
}
// Keep the draft and its validation state intact while the user decides.
function confirmDiscard(message){
  const box=document.createElement('div');
  box.className='leave-draft';
  box.innerHTML='<div class="leave-card">'+square('PenLine','amber')+'<h2 id="leave-title">Discard unsent changes?</h2>'+
    '<p>'+esc(message)+'</p><div>'+button('keep-editing','Keep editing','btn secondary')+
    button('discard','Discard','btn danger')+'</div></div>';
  for(const child of actionPage.children)child.inert=true;
  actionPage.append(box);
  actionPage.setAttribute('aria-labelledby','leave-title');
  updateHeading();
  window.scrollTo(0,0);
  box.querySelector('button').focus({preventScroll:true});
}
function resumeEditing(){
  actionPage.querySelector('.leave-draft')?.remove();
  for(const child of actionPage.children)child.inert=false;
  actionPage.setAttribute('aria-labelledby','pop-title');
  updateHeading();
  (actionPage.querySelector('input:not([readonly]),textarea')||document.getElementById('pop-title'))?.focus();
}
function closeAction(){
  if(actionPage.hidden)return;
  actionPage.hidden=true;
  actionPage.replaceChildren();
  actionPage.setAttribute('aria-labelledby','pop-title');
  actionPage.className='';
  document.getElementById('module-view').hidden=false;
  updateHeading();
  if(!document.getElementById('account-page')){
    window.scrollTo(0,origin.top);
    (origin.focus?.isConnected?origin.focus:document.getElementById('main')).focus({preventScroll:true});
  }
  origin=null;
}
function openNavigation(){
  drawer.className='drawer';
  drawer.innerHTML=document.getElementById('side').innerHTML;
  drawer.querySelector('.brand').insertAdjacentHTML('beforeend',
    '<span id="navigation-title" class="sr-only">Navigation</span><button class="iconbtn" type="button" aria-label="Close navigation">'+icon('X')+'</button>');
  drawer.showModal();
  drawer.querySelector('.nav-scroll').scrollTop=drawerScroll;
}
drawer.addEventListener('click',e=>{
  if(e.target.closest('[data-act],.brand button')||e.target===drawer&&e.clientX>drawer.getBoundingClientRect().right)drawer.close();
});
drawer.addEventListener('close',()=>{
  if(drawer.open)return;
  drawerScroll=drawer.querySelector('.nav-scroll')?.scrollTop||0;
  drawer.className='';
  drawer.replaceChildren();
});
window.addEventListener('resize',()=>{if(drawer.open&&innerWidth>=960)drawer.close()});
function leaveAccount(){
  if(document.getElementById('account-page'))parent.amsPortable.backToPortal();
}
function actionKeys(e,close){
  if(e.key!=='Escape'||drawer.open)return;
  if(document.getElementById('account-page'))leaveAccount();
  else if(!actionPage.hidden)close();
}
function frame({shell,roleName,title,context,contextIcon='CalendarDays',menu,quick,collapsed,person,id,portrait,content,disabled=false}){
  const dark=document.documentElement.dataset.theme==='dark';
  const main=document.getElementById('main');
  const scrollTop=shell.querySelector('.nav-scroll')?.scrollTop||0;
  shell.className=collapsed?'compact':'';
  shell.innerHTML=`<aside id="side">${menu}</aside><div class="column">
   <header><div class="head-left">
   ${button('drawer',icon('Menu',23),'iconbtn mobile','aria-label="Open navigation"')}
   ${button('collapse',icon('PanelLeft',20),'iconbtn desktop',`aria-label="${collapsed?'Expand':'Collapse'} sidebar" aria-expanded="${!collapsed}"`)}
   <span class="sep"></span><strong data-module="${esc(title)}">${esc(title)}</strong>
   <span class="bar-context" title="${esc(context)}">${icon(contextIcon,16)}<span>${esc(context)}</span></span></div>
   <div class="head-right">${button('find',icon('Search',19),'iconbtn open-find','aria-label="Search portal" title="Search portal (/)" aria-keyshortcuts="Control+k Meta+k /"'+(disabled?' disabled':''))}
   ${button('refresh',icon('RefreshCw',17),'iconbtn bar-refresh','aria-label="Refresh records" title="Refresh records"')}
   <div class="notification-center">
     <button type="button" class="iconbtn" id="notification-toggle" aria-label="Notifications" aria-expanded="false" aria-controls="notifications" title="Notifications">${icon('Bell',19)}</button>
     <section id="notifications" aria-label="Recent notifications" hidden></section>
   </div>
   ${button('theme',icon(dark?'Sun':'Moon',19),'iconbtn',`aria-label="Switch to ${dark?'light':'dark'} theme"`)}
   ${button('identity',portrait+'<span class="sr-only">Open account menu for </span><span class="identity-label"><span>'+esc(person.name)+'</span><b>'+roleLabel(person.role)+' · '+esc(id)+'</b></span>'+icon('ChevronDown',15),'identity','id="identity" aria-haspopup="dialog" aria-expanded="false"')}
   </div></header>
   <main id="main" tabindex="-1"><div id="module-view"></div></main>${quick}
  </div>`;
  shell.querySelector('.nav-scroll').scrollTop=scrollTop;
  const slot=document.getElementById('main');
  if(main)slot.replaceWith(main);
  else slot.append(actionPage);
  document.getElementById('module-view').innerHTML=content;
  updateHeading();
  document.title=title+' · '+roleName+' '+id+' · AMS';
}
function dashboard({role,context,contextIcon='CalendarDays',first,portrait,summary,actions,stats,hints,left,right}){
  return `<section class="hero">
    <div class="hero-content">${portrait}<div class="hero-copy">
      <div class="hero-role">${esc(role)} dashboard</div>
      <h1>Welcome, ${esc(first)}!</h1><p>${esc(summary)}</p>
      <span class="hero-context">${icon(contextIcon,15)} ${esc(context)}</span>
    </div></div>
    <div class="hero-actions">${actions}</div></section>
    <section class="metrics" aria-label="${esc(role)} summary">${stats.map(([ic,tone,label,num,act],i)=>button('go:'+act,`
      <span class="metric-label">${esc(label)}</span>${square(ic,tone)}
      <strong>${num}</strong><small>${esc(hints[i])}</small>${icon('ArrowUpRight',17)}`,'metric panel')).join('')}</section>
    <div class="grid">${left}${right}</div>`;
}
function chart(title,series,total,center,dest,colors){
  let offset=0;
  const slices=series.map(d=>{
    if(!d.n)return '';
    const width=d.n/total*100;
    const part=`<circle data-segment="${d.value}" data-drill="${dest(d.value)}" cx="64" cy="64" r="54" pathLength="100" fill="none" stroke="var(--chart-${colors[d.value]})" stroke-width="15" stroke-dasharray="${d.n===total?100:Math.max(0.1,width-1.3)} 100" stroke-dashoffset="-${offset}"/>`;
    offset+=width;return part;
  }).join('');
  const key=series.map(({value,label,n})=>button(dest(value),`<span class="swatch" style="background:var(--chart-${colors[value]})"></span><span>${label}</span><b>${n}</b>${icon('ChevronRight',15)}`,'key',`data-segment="${value}" data-label="${label}" data-percent="${Math.round(n/total*100)}%"`)).join('');
  return panel(title,'',`<div class="plot"><div class="ring"><svg viewBox="0 0 128 128" aria-hidden="true">${slices}</svg><div data-center="${center}" data-total="${total}"><b>${total}</b><span>${center}</span></div></div><div class="legend">${key}</div></div>`,'chart');
}
function bindChart(shell){
function chartFocus(element){
 const ring=shell.querySelector('.ring');
 if(!ring)return;
 const group=element?.closest?.('[data-segment]')?.dataset.segment;
 const key=group&&[...shell.querySelectorAll('.key')].find(k=>k.dataset.segment===group);
 const center=ring.querySelector('div');
 center.querySelector('b').textContent=key?key.dataset.percent:center.dataset.total;
 center.querySelector('span').textContent=key?key.dataset.label:center.dataset.center;
 center.classList.toggle('highlight',!!key);
 for(const slice of ring.querySelectorAll('circle'))slice.classList.toggle('dim',!!key&&slice.dataset.segment!==group);
}
for(const type of ['pointerover','focusin'])shell.addEventListener(type,e=>{if(e.target.closest('[data-segment]'))chartFocus(e.target)});
for(const type of ['pointerout','focusout'])shell.addEventListener(type,e=>{if(e.target.closest('[data-segment]'))chartFocus(e.relatedTarget)});
}
function finderResults(items){
 let group='';
 return items.map(item=>{
   const head=item.kind===group?'':`<h3>${item.kind}</h3>`;group=item.kind;
   return head+button(item.action,icon(item.icon,19)+`<span>${esc(item.title)}<small>${esc(item.hint)}</small></span>`+icon('ArrowRight',16),'finder-link');
 }).join('')||'<p class="no-match">No matches in your portal. Try a different name or ID.</p>';
}
function finderKeys(e,open){
 if(e.isComposing||e.altKey||drawer.open||document.getElementById('account-page'))return;
 if(actionPage.hidden&&!e.target.closest('input,select,textarea,[contenteditable]')&&
   (((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k')||e.key==='/')){
   e.preventDefault();open();return;
 }
 if(actionPage.hidden||!actionPage.querySelector('#jump-query'))return;
 const links=Array.from(actionPage.querySelectorAll('.finder-link'));
 if(e.key==='Enter'&&e.target.id==='jump-query'){e.preventDefault();links[0]?.click();return;}
 if(e.key!=='ArrowDown'&&e.key!=='ArrowUp')return;
 e.preventDefault();
 const controls=[actionPage.querySelector('#jump-query'),...links];
 controls[(controls.indexOf(e.target)+(e.key==='ArrowDown'?1:-1)+controls.length)%controls.length].focus();
}
return {esc,icon,pill,square,button,link,actionPage,openAction,closeAction,confirmDiscard,resumeEditing,openNavigation,actionKeys,leaveAccount,updateHeading,empty,panel,sidebar,dock,frame,dashboard,chart,bindChart,finderResults,finderKeys};
})();
