(() => {
'use strict';
const keyOf=x=>x.offering||x.code;
const course=id=>view()?.offerings.find(c=>keyOf(c)===id);
const classLabel=c=>c.code+(c.sectionName?' · '+c.sectionName:'');
window.amsAssignments=()=>snapshot?.offerings;
const people={...Model.people};
const $ = s=>document.querySelector(s);
const shell=$('#shell'), actionPage=PortalUI.actionPage, messages=$('#messages');
const {esc,icon,pill,square,button,link,empty,panel}=PortalUI;
const fmt=t=>new Date(t).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'UTC'})+' UTC';
const badge=s=>pill(s,({Registered:'green',Dropped:'gray',Submitted:'blue',Published:'green',Returned:'amber',Full:'gray',Eligible:'green',Prerequisite:'amber',Pending:'amber',Closed:'gray'})[s]);
const avatars={S01:'blue',S02:'purple',I01:'teal',I02:'amber',R01:'purple'};
const avatar=id=>`<span aria-hidden="true" class="avatar ${avatars[id]||'blue'}">${people[id].name.split(/\s+/).slice(0,2).map(w=>w[0]).join('')}</span>`;
const nav={
  Student:{dashboard:['LayoutDashboard','Dashboard'],courses:['BookOpen','Courses'],registrations:['ClipboardCheck','My registrations'],results:['GraduationCap','My results']},
  Instructor:{dashboard:['LayoutDashboard','Dashboard'],classes:['BookOpen','My classes'],roster:['Users','Class lists'],marks:['NotebookPen','Mark entry'],submitted:['Send','Submitted'],returned:['Undo2','Returned']},
  Registrar:{dashboard:['LayoutDashboard','Dashboard'],review:['ClipboardList','Review queue'],returned:['Undo2','Returned'],published:['BadgeCheck','Published'],events:['History','Event history']}
};

for(const pages of Object.values(nav)){
 pages.tasks=['ClipboardList','My tasks'];
}
// One confirmed snapshot backs all views. Only fresh reads and successful writes replace it.
const storageKey='astu.ams.phase1.2';
let receipt=null,listOrder='',listQuery='',rosterCourse='';
let page='dashboard', filter='', mode='term', collapsed=false;
let actionState=null, afterDiscard, timer, working=false, memory={};
let snapshot,readState=null,requestId=0,discarding=false;
const role=()=>people[actor].role;
const states=ComponentStates;
const storage=(()=>{try{const s=window.localStorage;s.getItem(storageKey);return s}catch{return null}})();
const persistent=!!storage;
let api;
const query = new URLSearchParams(parent.amsPortable.search);
const account=parent.amsPortable.who();
if(account?.id)people[account.id]=account;
const actor=account.id;
if (query.get('dataset')==='example') mode='example';
const dataset=()=>mode==='term'?'sample':'example';
const channel = typeof BroadcastChannel==='function' ? new BroadcastChannel('ams.data.'+location.port) : null;
const offline=parent.amsPortable.offline;
const inbox=['Inbox','Inbox'],reports=['ChartColumn','Reports'];
const registryMenus={
  Registrar:{inbox,reports,grading:['GraduationCap','Grading policy'],timetable:['CalendarDays','Timetables'],policy:['ListChecks','Registration rules'],setup:['Building2','Academic setup'],students:['Users','Student records'],corrections:['ClipboardCheck','Corrections']},
  Instructor:{inbox,reports,assessments:['ClipboardList','Assessments'],timetable:['CalendarDays','My timetable']},
  Student:{inbox,transcript:['ScrollText','My transcript'],gpa:['GraduationCap','My GPA'],timetable:['CalendarDays','My timetable'],adddrop:['ClipboardCheck','Add / drop'],studentfile:['GraduationCap','My student record']}
};
const hasRegistry=()=>!offline&&mode==='term'&&!!registryMenus[role()];
const practiceRegistration=()=>offline&&mode==='term'&&role()==='Student';
const pagesForRole=()=>({...nav[role()],...(hasRegistry()?registryMenus[role()]:
  practiceRegistration()?{adddrop:registryMenus.Student.adddrop}:{}),inbox,support:SupportUI.page});
/* REGISTRY */
window.addEventListener('ams-refresh',()=>{
 if(working)return;
 PortalUI.leaveAccount();
 requestClose(()=>refreshView(true));
});
function announce(reset=false){ channel?.postMessage({dataset:dataset(),reset}); }
function getLocal(key){
 if(Object.hasOwn(memory,key))return memory[key];
 try{return storage?.getItem(key)??null}catch{return null}
}
function store(key,value){
 if(key===storageKey+'.compact'){parent.amsPortable.savePrefs({compact:value==='true'});return}
 if(key===storageKey+'.theme'){parent.amsPortable.savePrefs({theme:value});return}
 if(key===storageKey+'.start.'+actor){parent.amsPortable.savePrefs({home:value});return}
 memory[key]=value;
 try{storage?.setItem(key,value)}catch{flash('Preference kept for this tab only.','blue')}
}
const view=()=>snapshot;
const current=()=>view().rows;
const rowById=id=>current().find(r=>r.id===id);
const onGoing=Model.editable;
function loadNow(){
 const token=requestId;
 const client=api=new AMSClient(actor,dataset(),{people});
 snapshot=null;readState={kind:'loading'};
 client.refresh().then(data=>{
  if(token!==requestId||client!==api)return;
  snapshot=data;readState=null;render();
 }).catch(error=>{
  if(token!==requestId||client!==api)return;
  snapshot=null;readState={kind:error.kind||'read',message:error.kind?error.message:offline?'Cannot load records. Try switching samples.':'Cannot load records. Check the local server, then retry.'};
  render();
 });
}
function refreshView(defer=false){
 const token=++requestId;
 closePage();receipt=null;
 if(!defer){loadNow();render();return}
 snapshot=null;readState={kind:'loading'};render();$('#main').focus({preventScroll:true});
 // Let the browser paint the pending state.
 const finish=()=>{
  if(token!==requestId)return;
  loadNow();render();$('#main').focus({preventScroll:true});
  if(!readState)flash('Records refreshed.','blue');
 };
 requestAnimationFrame(()=>requestAnimationFrame(finish));
}
function readPanel(){
 const title=pagesForRole()[page][1],loading=readState.kind==='loading';
 const head=`<div class="page-title"><h1>${title}</h1></div>`;
 if(loading){
  const rows=Array.from({length:4},()=>'<div class="skeleton-row"><i></i><span><i></i><i></i></span><i></i></div>').join('');
  return head+`<section class="panel waiting-panel"><div class="loading-label" role="status">${spinner()} Loading ${title.toLowerCase()}…</div>
   <div aria-busy="true" aria-hidden="true">${rows}</div></section>`;
 }
 const damaged=readState.kind==='damaged';
 const recovery=offline&&damaged&&actor==='R01'?
   button('export-damaged','Export original','btn secondary')+button('reset','Reset damaged sample','btn danger'):'';
 return head+`<section class="panel problem-panel">${square(damaged?'Database':'CircleAlert','amber')}
 <div role="alert"><h2>${damaged?'Saved data needs attention':'Records unavailable'}</h2><p>${esc(readState.message)}</p></div>
 <div>${primary('retry-read','Retry','RefreshCw')}${recovery}${button('dataset','Demo data','btn secondary')}</div></section>`;
}
const spinner=()=>'<span class="spinner" aria-hidden="true"></span>';

page=Object.hasOwn(pagesForRole(),query.get('page'))?query.get('page'):startPage();
if(page==='setup'&&Object.hasOwn(setupLabels,query.get('section')))filter=query.get('section');
collapsed=parent.amsPortable.prefs().compact;
document.documentElement.dataset.theme=parent.amsPortable.prefs().theme;
function flash(text,tone='green') {
  clearTimeout(timer);messages.innerHTML=`<span>${icon(tone==='green'?'CircleCheck':'Info')}${esc(text)}</span>`;
  timer=setTimeout(()=>messages.replaceChildren(),4500);
}
function startPage(){
   return parent.amsPortable.prefs().home;
 }
function taskPage(v){
 const list=Workspace.tasks(v,role(),people);
 const selected=list.filter(t=>!filter||t.group===filter);
 const preferred=startPage()==='tasks';
 const tabs=[['','All tasks'],...Object.entries(Workspace.label).filter(([group])=>list.some(t=>t.group===group)||filter===group)];
 const info=role()==='Student'?'Check your course options, confirmed places and released results.':role()==='Instructor'?'Corrections come first, followed by new marks and items under review.':'Review revised submissions first, then check the remaining records.';
 const items=selected.map(t=>{
   const context=t.person?[t.code,t.person,t.state,'v'+t.version].join(' · '):t.code;
   const tone={ready:'blue',waiting:'gray',done:'green',blocked:'amber'}[t.group];
   return `<div class="task-item">${square(t.icon,t.tone)}
     <div class="task-details"><small>${esc(context)}</small><h2>${button(t.person?'record:'+t.id:t.action,esc(t.title),'task-detail-link')}</h2><p>${esc(t.description)}</p></div>
     ${pill(Workspace.label[t.group],tone)}
     ${button(t.action,t.verb+icon('ChevronRight',16),'btn '+(t.group==='ready'?'primary':'secondary'),`aria-label="${esc(t.verb+' · '+context)}"`)}
   </div>`;
 }).join('');
 return `<div class="page-title task-title"><div><h1>My tasks</h1><p>${info}</p></div>${button('preference',icon(preferred?'CircleCheck':'House',17)+(preferred?'Opens first':'Set as start page'),'btn secondary',`aria-pressed="${preferred}" aria-label="Open My tasks first for ${actor}"`)}</div>
   <section class="panel task-list" aria-label="Tasks for ${actor}"><div class="tabs" role="group" aria-label="Task status">${tabs.map(([key,label])=>button('filter:'+key,label+' <b>'+list.filter(t=>!key||t.group===key).length+'</b>','tab',`aria-pressed="${filter===key}"`)).join('')}</div>
    ${items||(filter?empty('CircleCheck','Nothing in this view','Choose another status to see more records.',link('filter:','Show all tasks')):empty('Inbox','No tasks yet',role()==='Instructor'?'New registrations will appear here for your assigned classes.':'Review tasks will appear when instructors submit marks.',link('dataset','Try the worked example')))}</section>
    <div class="task-footer">${link('go:dashboard','See dashboard')}<small>${preferred?'My tasks opens first for '+actor+'. Select “Opens first” to restore Dashboard.':'Dashboard opens first for '+actor+'.'}</small></div>`;
}
function findDialog(){
 showPage('Search this portal',`<div class="search-field">${icon('Search',20)}<input aria-label="Search pages and records" id="jump-query" type="search" placeholder="${role()==='Student'?'Find a course or page':'Student, course or page'}" autocomplete="off"></div>
 <small class="find-hint">${actor} · ${role()} portal</small><div id="found"></div>`,'','finder');
 updateSearch('');
}
function updateSearch(q){
 const items=Workspace.index(view(),role(),people,pagesForRole()).filter(i=>Workspace.matches(q,i.title,i.hint,i.kind));
 $('#found').innerHTML=PortalUI.finderResults(items);
}
document.addEventListener('keydown',e=>{
 if(!working)PortalUI.actionKeys(e,requestClose);
 if(!working&&!readState)PortalUI.finderKeys(e,findDialog);
});
function savedNotice(){
 if(!receipt)return '';
 const {text,action,label}=receipt;
 return `<div class="saved-notice green" role="status">${icon('CircleCheck',20)}<strong>${esc(text)}<small>${esc(receipt.detail)}</small></strong>${link(action,label)}${button('dismiss',icon('X',17),'iconbtn','aria-label="Dismiss confirmation"')}</div>`;
}
function deskMenu(v){
 const counts={};
 if(v&&role()==='Instructor'){
   counts.marks=v.rows.filter(r=>r.state==='Registered').length;
   counts.returned=v.rows.filter(r=>r.state==='Returned').length;
 }
 if(v&&role()==='Registrar')counts.review=v.rows.filter(r=>Model.reviewable(r)&&(!r.submissions||r.departmentApproved)).length;
 const utilities=SupportUI.link(page)+
   button('refresh',icon('RefreshCw',18)+'<span>Refresh records</span>','nav-btn drawer-refresh')+
   button('dataset',icon('FlaskConical',18)+'<span>Demo data</span>','nav-btn','aria-label="Demo data"');
 const groups=Workspace.groups(role());
 if(practiceRegistration())groups[1]=[...groups[1],'adddrop'];
 if(hasRegistry()){
   groups[0]=[...groups[0],'inbox'];
   if(role()==='Instructor'){
     groups[1]=[...groups[1],'timetable','reports'];
     groups[2]=['Assessment','assessments',...groups[2].slice(1)];
   }else groups.splice(1,0,[role()==='Registrar'?'Administration':'Student records',...Object.keys(registryMenus[role()]).filter(id=>id!=='inbox')]);
   if(v?.registry&&role()==='Registrar')counts.corrections=v.registry.corrections.filter(x=>x.status==='Pending').length;
 }
 return PortalUI.sidebar(pagesForRole(),groups,page,counts,utilities);
}
function dock(){
 const quick=({Student:'courses',Instructor:'marks',Registrar:'review'})[role()];
 const label={Student:'Courses',Instructor:'Marks',Registrar:'Review'}[role()];
 return PortalUI.dock(nav[role()],page,[['dashboard','Home'],['tasks','Tasks'],[quick,label]]);
}
function pageBody(v){
  if(readState)return readPanel();
  if(page==='support')return SupportUI.opening;
  if(ReportUI.supports(page))return ReportUI.opening(page);
  const renderers={grading:gradingPage,assessments:assessmentPage,gpa:gpaPage,timetable:timetablePage,
    policy:rulesPage,adddrop:addDropPage,dashboard:home,tasks:taskPage};
  if(Object.hasOwn(renderers,page))return renderers[page](v);
  if(v.registry&&Object.hasOwn(registryMenus[role()],page))return registryPage(v.registry);
  return modulePage(v);
}
function render(){
  if(!Object.hasOwn(pagesForRole(),page))page='dashboard';
  parent.amsPortable.rememberPage(page,dataset(),page==='setup'?filter:'');
  const roleName=role(), v=readState?null:view(), title=pagesForRole()[page][1];
  const content=`
    ${!persistent?'<div class="note amber">Your browser cannot save preferences between visits.</div>':''}
    ${mode==='example'?`<div class="example-strip">${icon('FlaskConical',16)}<span>Worked example</span>${button('mode:term','Back to my sample'+icon('ArrowRight',14),'text-link')}</div>`:''}
    ${savedNotice()}
    ${pageBody(v)}`;
  PortalUI.frame({shell,roleName,title,context:termLabel(v),menu:deskMenu(v),quick:dock(),collapsed,
    person:people[actor],id:actor,portrait:avatar(actor),content,disabled:!!readState});
  if(v){
    ReportUI.mount(page,v);
    if(page==='support')SupportUI.mount(dataset(),v);
  }
}

const termLabel=v=>v?.currentTerm?.name||v?.offerings[0]?.termName||'Sample term';
function home(v){
  const a=role(), r=v.rows, o=v.offerings, pub=r.filter(x=>x.state==='Published').length;
  const back=r.filter(x=>x.state==='Returned').length, queue=r.filter(x=>x.state==='Submitted').length;
  const joinable=o.filter(x=>x.status==='Eligible').length, first=people[actor].name.split(' ')[0];
  let summary, cta, stats, left, right;
  const waiting=r.filter(x=>x.state==='Registered').length;
  const hints={
    Student:[joinable+' eligible',v.schedule?.reserved?'Pending approval':r.length?'Places confirmed':'No places reserved',pub?'Ready to view':r.length?'Awaiting release':'No results yet'],
    Instructor:[r.length+(r.length===1?' enrolment':' enrolments'),waiting?'New entries':'No new entries',back?'Correction needed':'All caught up'],
    Registrar:[queue?'Decision required':'Queue clear','With instructors','Results released']
  }[a];
  if(a==='Student'){
    summary=pub?`You have ${pub===1?'a published result':pub+' published results'} to review.`:
      r.length?`You’re registered for ${r.length} ${r.length===1?'course':'courses'}. View your registration details.`:
      joinable?`You can register for ${joinable} of ${o.length} courses this term.`:'No courses are available for you right now. Check the course details.';
    cta=pub?['results','View my results']:r.length?['registrations','My registrations']:['courses','Explore courses'];
    if(v.schedule?.reserved){
      summary='You have '+v.schedule.reserved+' credits pending department approval. Your seats are reserved.';
      cta=['adddrop','View requests'];
    }
    stats=[['BookOpen','blue','Courses offered',o.length,'courses'],['ClipboardCheck','teal','My registrations',r.length,'registrations'],['GraduationCap','purple','Published results',pub,'results:Published']];
    left=panel('Course offerings',link('go:courses','View all'),courseList(o,true));
    right=graph('Course eligibility',o.map(c=>c.status),[['Eligible','Eligible'],['Registered','Registered'],['Prerequisite','Prerequisite needed'],['Full','Full'],['Closed','Closed'],['Pending','Pending']], 'courses');
  } else if(a==='Instructor'){
    summary=back?`${back} ${back===1?'mark needs':'marks need'} correction before resubmission.`:waiting?`${waiting} ${waiting===1?'mark is':'marks are'} ready for entry across your classes.`:'Check assigned courses, class lists and submitted marks.';
    cta=back?['returned','Review corrections']:waiting?['marks','Enter marks']:['classes','View my classes'];
    stats=[['BookOpen','blue','My classes',o.length,'classes'],['NotebookPen','teal','To mark',waiting,'marks'],['Undo2','amber','Returned',back,'returned']];
    const urgent=r.filter(onGoing).sort((a,b)=>Number(b.state==='Returned')-Number(a.state==='Returned'));
    left=urgent.length?panel('Needs attention',link('go:tasks','All tasks'),
      staffList(urgent.slice(0,2),'marks')+subsection('Assigned classes',classList(v))):
      panel('Assigned classes',link('go:roster','Class lists'),classList(v));
    right=graph('Assessment status',r.map(x=>x.state),[['Registered','To mark'],['Submitted','Submitted'],['Returned','Returned'],['Published','Published']],'roster');
  } else {
    const awaiting=r.filter(x=>x.state==='Submitted'&&x.submissions&&!x.departmentApproved).length;
    summary=awaiting?(queue-awaiting)+' ready for publication review · '+awaiting+' awaiting department approval.':queue?`${queue} ${queue===1?'submission is':'submissions are'} waiting for your review.`:'Review submitted marks, return corrections and publish results.';
    cta=queue?['review','Review submissions']:['events','View event history'];
    stats=[['ClipboardList','blue','Awaiting review',queue,'review'],['Undo2','amber','Returned',back,'returned'],['BadgeCheck','teal','Published',pub,'published']];
    const reviewRows=r.filter(x=>x.state==='Submitted');
    const queueList=reviewRows.length||!v.events.length?staffList(reviewRows,'review'):'<p class="quiet">No marks are waiting for review.</p>';
    left=panel('Review queue',link('go:review','View queue'),queueList+
      (v.events.length?subsection('Latest events',history(v.events.slice(0,2))):''));
    right=graph('Publication status',r.map(x=>x.state),[['Submitted','In review'],['Published','Published'],['Returned','Returned'],['Registered','Awaiting entry']],'events',true);
  }
  const actions=button('go:'+cta[0],cta[1]+icon('ArrowRight',17),'btn primary')+
    button('go:tasks',icon('ClipboardList',16)+'My tasks','btn ghost');
  return PortalUI.dashboard({role:a,context:termLabel(v),portrait:avatar(actor),first,summary,actions,stats,hints,left,right});
}
const subsection=(title,body)=>'<div class="subsection"><h3>'+title+'</h3>'+body+'</div>';
const graphColor={Eligible:'blue',Registered:'teal',Prerequisite:'amber',Full:'gray',Closed:'amber',Pending:'amber',Submitted:'blue',Returned:'amber',Published:'purple'};
function graph(title,values,groups,destination,registrar=false){
  if(!values.length) {
    const steps=registrar?['Open a submitted mark',...(view()?.assessment?['Check department approval']:[]),'Return it with a reason or publish','Check the recorded events']:['Open an assigned class','Submit a mark from 0 to 100','Correct any returned marks'];
    return panel(registrar?'Review workflow':'Marking workflow','',
      '<div class="quick"><ol class="steps">'+steps.map((t,i)=>'<li><span>'+(i+1)+'</span><b>'+t+'</b></li>').join('')+'</ol>'+(link('dataset','Try the worked example'))+'</div>','chart');
  }
  const series=groups.map(([value,label])=>({value,label,n:values.filter(x=>x===value).length})).filter(d=>d.n||['Registered','Submitted','Returned','Published'].includes(d.value));
  const dest=value=>registrar?({Submitted:'go:review',Returned:'go:returned',Published:'go:published',Registered:'pending-entry'})[value]:'go:'+destination+':'+value;
  const center=role()==='Student'?'Courses':values.length===1?'Record':'Records';
  return PortalUI.chart(title,series,values.length,center,dest,graphColor);
}
PortalUI.bindChart(shell);
const nameBlock=(c,desc)=>`<div class="name-block">${square(c.icon,c.tone)}<div><h3>${esc(c.title)}</h3><small>${esc(classLabel(c))} <span>·</span> ${desc}</small></div></div>`;
const meter=(n,cap,tone)=>cap>12?'<progress class="class-meter" max="'+cap+'" value="'+n+'"></progress>':`<div class="places ${tone}" aria-hidden="true">${Array.from({length:cap},(_,i)=>'<i class="'+(i<n?'filled':'')+'"></i>').join('')}</div>`;
function courseList(list,compact=false){
 return list.length?list.map(c=>{
  const eligible=c.status==='Eligible',locked=c.status==='Prerequisite',full=c.status==='Full';
  const text=c.pending?'Pending':c.blocked?'Closed':locked?'Requires '+c.prerequisite:full?'Full':eligible?(c.left===1?'1 seat left':c.left+' seats left'):'Registered';
  const tone=({Eligible:'green',Registered:'blue',Prerequisite:'amber',Full:'gray',Closed:'amber',Pending:'amber'})[c.status];
  const reason=c.pending?'Seat reserved':c.blocked?'Check details':locked?'Previous pass required':full?'No seats available':eligible?'Open for registration':'Your place is confirmed';
  return `<div class="offering row">
    ${nameBlock(c,people[c.instructor]?.name||'Unassigned')}
    <div class="availability">${pill(text,tone)}${compact?'':'<small>'+reason+'</small>'}</div>
    ${button('course:'+keyOf(c),eligible?'Register':c.registered?'View':'Details','btn '+(eligible?'tint':'secondary'),`aria-label="${eligible?'Register for':c.registered?'View':'Details of'} ${c.code}"`)}
  </div>`;
 }).join(''):empty('BookOpen','No matching courses','No courses match this filter.',link('clear-list','Show all courses'));
}
function classList(v){
 return v.offerings.map(c=>{
  const entries=v.rows.filter(x=>keyOf(x)===keyOf(c)),n=entries.length,k=entries.filter(onGoing).length;
  return `<div class="row course class-row">${nameBlock(c,n+' of '+c.capacity+(c.capacity===1?' seat filled':' seats filled')+meter(n,c.capacity,c.tone))}<div class="row-actions">${pill(n?k?k+' to edit':'Up to date':'No registrations',k?'amber':n?'green':'gray')}${button('go:roster:'+keyOf(c),icon('ChevronRight'),'iconbtn',`aria-label="Open ${c.code} class list"`)}</div></div>`;
 }).join('');
}

function staffList(rows,context){
 if(!rows.length){
   const [title,desc]=({
    review:['No submissions yet','Marks will appear here after an instructor submits them.'],
    marks:['No marks due','New registrations will appear here. Use Returned to correct earlier marks.'],
    returned:['No returned marks','Marks sent back for correction will appear here.'],
    submitted:['No submitted marks','Marks submitted for review will appear here.'],
    published:['No published marks','Released results will appear here.'],
    roster:['No matching registrations','Students appear on the roster after registration.']
   })[context];
   return filter?empty('Inbox','No matches','No records match this filter.',link('filter:','Clear filter')):empty('Inbox',title,desc,link('dataset','Try the worked example'));
 }
 return rows.map(r=>{
   const instr=role()==='Instructor';
   const previous=role()==='Registrar'&&r.state==='Submitted'?view().events.find(e=>e.id===r.id&&e.state==='Returned')?.reason:'';
   const reason=r.reason||(previous?'Previous return — '+previous:'');
   const act=instr&&onGoing(r)?'mark':!instr&&r.state==='Submitted'?'review':'record';
   const label=act==='mark'?(r.state==='Returned'?'Correct':'Enter mark'):act==='review'?'Review':'Details';
   return `<div class="row staff"><div class="name-block">${avatar(r.student)}<div><h3>${button('record:'+r.id,people[r.student].name,'inline-record')} <small>${r.student}</small></h3><small>${r.code} · ${esc(course(keyOf(r)).title)}</small>${reason?`<small class="feedback">${esc(reason)}</small>`:''}</div></div><div class="row-actions"><span class="score">${r.mark??'—'}<small> / 100</small></span>${r.state==='Submitted'&&r.submissions?pill(r.departmentApproved?'With Registrar':'With department',r.departmentApproved?'green':'amber'):badge(r.state)}<small>v${r.version}</small>
    ${button(act+':'+r.id,label,'btn secondary',`aria-label="${label} · ${r.student} ${r.code}"`)}</div></div>`;
 }).join('');
}

function history(events,detail=false){
 if(!events.length)return empty('History','No events in this view','Saved registrations and mark decisions will appear here.');
 return `<ol class="events">${events.map(e=>`<li><span class="sequence">${e.seq}</span><div class="event-title"><h3>${esc(classLabel(course(e.offering||e.id.split('-').slice(1).join('-'))))+' · '+e.id.split('-')[0]} &nbsp; ${badge(e.state)} &nbsp; v${e.version}</h3><small>${people[e.actor].name} · ${e.actor} &nbsp; ${fmt(e.time)}</small>${detail?`<small class="event-person">${people[e.id.split('-')[0]].name} · ${esc(course(e.offering||e.id.split('-').slice(1).join('-')).title)}</small>`:''}${e.reason?`<p>${esc(e.reason)}</p>`:''}</div>${detail&&view().rows.some(r=>r.id===e.id)?button('record:'+e.id,'<span>Record</span>'+icon('ChevronRight',16),'event-link',`aria-label="View history for ${e.id} from event ${e.seq}"`):''}</li>`).join('')}</ol>`;
}
// Shared visible list with a single keyboard and reading order at every width.
let listOffset=0,listLimit=5,layoutPreferences={},refineOpen=false;
function readList(v){
 return RecordSets.read(v,role(),page,people,{query:listQuery,filter,section:rosterCourse,order:listOrder,limit:listLimit,offset:listOffset});
}
const cardMode=()=>layoutPreferences[actor+'-'+page]??['classes','courses'].includes(page);
function pager(d){
 const select=`<label>Per page <select id="page-limit" aria-label="Records per page">${[5,10,20].map(n=>`<option ${n===listLimit?'selected':''}>${n}</option>`).join('')}</select></label>`;
 const more=d.total>5?select+
   button('page-back',icon('ChevronLeft',18),'iconbtn','aria-label="Previous page" '+(!d.start?'disabled':''))+
   button('page-next',icon('ChevronRight',18),'iconbtn','aria-label="Next page" '+(d.start+listLimit>=d.count?'disabled':'')):'';
 const n=d.count===1?'record':'records';
 const range=d.count>listLimit?`${d.start+1}–${d.start+d.rows.length} of `:'';
 return `<div class="pager"><span>${range}${d.count} ${n}${d.count!==d.total?' · '+d.total+' total':''}</span>${more}</div>`;
}
function recordAction(item){
 const {c,record:r}=item;
 if(page==='classes')return ['go:roster:'+keyOf(c),'Class list','ArrowRight'];
 if(role()==='Student'){
   if(page==='courses'&&c.status==='Eligible')return ['course:'+keyOf(c),'Register','Plus'];
   return ['course:'+keyOf(c),page==='results'&&r.state==='Published'?'View result':'Details','ChevronRight'];
 }
 if(role()==='Instructor'&&onGoing(r))return ['mark:'+r.id,r.state==='Returned'?'Correct':'Enter mark','PenLine'];
 if(role()==='Registrar'&&Model.reviewable(r))return ['review:'+r.id,'Review','ArrowRight'];
 return ['record:'+r.id,'Details','ChevronRight'];
}
function cell(item,id){
 const {record:r,c,values,student,status}=item;
 const action=recordAction(item);
 const primaryTitle=(key,art,title,detail)=>button(key,art+`<span><b>${esc(title)}</b><small>${esc(detail)}</small></span>`,'open-row');
 switch(id){
 case 'title':return primaryTitle(page==='classes'?'class-info:'+keyOf(c):'course:'+keyOf(c),square(c.icon,c.tone),c.title,classLabel(c));
 case 'student':return primaryTitle('record:'+r.id,avatar(student),people[student].name,student);
 case 'code':return `<div class="two-line"><b>${esc(classLabel(c))}</b><small>${esc(c.title)}</small></div>`;
 case 'instructor':return `<span class="tutor">${esc(values.instructor)}</span>`;
 case 'progress':return !values.seats?pill('Empty class','gray'):values.progress?pill(values.progress+' to mark','amber'):pill('Up to date','green');
 case 'status':
   if(page==='courses'&&c.status==='Prerequisite')return pill('Requires '+c.prerequisite,'amber');
   if(status==='Awaiting publication')return pill(status,'gray');
   return status==='Submitted'&&r.submissions?pill(r.departmentApproved?'With Registrar':'With department',r.departmentApproved?'green':'amber'):badge(status);
 case 'version':return `<span class="rev">v${r.version}</span>`;
 case 'reason':return `<span class="reason-text">${esc(r.reason)}</span>`;
 case 'seats':{
   const classroom=page==='classes';
   const seats=classroom?values.seats:c.left;
   return `<div class="capacity"><b>${seats}</b><span> / ${c.capacity} ${classroom?'filled':'left'}</span>${meter(seats,c.capacity,c.tone)}</div>`;
 }
 case 'mark':return r.mark===null?'<span class="pending-value">—</span>':`<strong class="score">${r.mark} / 100${r.grade?' · '+esc(r.grade):''}</strong>`;
 case 'action':{
   const [key,label,ic]=action;
   const active=['Register','Review','Correct','Enter mark'].includes(label);
   return button(key,label+icon(ic,15),'btn '+(active?'tint':'secondary'),`aria-label="${label} · ${student?student+' ':''}${c.code}"`);
 }
 }
}
function recordTable(d){
 const heading=d.cols.map(({id,label})=>{
   if(id==='action')return '<th scope="col">Action</th>';
   const active=listOrder.replace(/^-/,'')===id;
   const sort=active?(listOrder.startsWith('-')?'descending':'ascending'):'none';
   return `<th scope="col" aria-sort="${sort}">${button('sort:'+id,label+icon(active?'ArrowDown':'ChevronsUpDown',14),'sort-column',`aria-label="Sort by ${label}"`)}</th>`;
 }).join('');
 const body=d.rows.map(item=>{
   const cells=d.cols.map(({id,label},i)=>`<td role="cell" class="field-${id}">${i>0&&id!=='action'?`<span class="field-label">${label}</span>`:''}${cell(item,id)}</td>`).join('');
   const type=role()==='Student'?'offering':page==='classes'?'teaching':'staff';
   return `<tr role="row" data-tone="${item.c.tone}" class="${type}">${cells}</tr>`;
 }).join('');
 return `<div class="table-shell"><table class="records" role="table" aria-label="${RecordSets.labels[page][0]}">
   <thead role="rowgroup"><tr role="row">${heading}</tr></thead><tbody role="rowgroup">${body}</tbody></table></div>`;
}
function emptyModule(v){
 const content={
   courses:['No current offerings','The Registrar has not published courses for this term.','refresh','Refresh records'],
   registrations:['No registrations yet','Choose an eligible course to reserve a seat.','go:courses:Eligible','Browse eligible courses'],
   results:['No results yet','Your confirmed places and released results will appear here.','go:courses','Browse courses'],
   marks:['No marks due','Look in Returned for corrections or check the full class list.','go:roster','Open class lists'],
   submitted:['No marks in review','New submissions will appear here while under review.','go:marks','Open mark entry'],
   returned:['No returned marks','Corrections will appear here with the reason for return.','go:tasks','Open my tasks'],
   review:['No pending submissions','Submitted marks will appear here for a decision.','go:tasks','Open my tasks'],
   published:['No results released','Published records will appear here and become read-only.','go:review','Open review queue'],
   roster:['No registrations yet','A student must register for an assigned course first.','go:classes','Open my classes'],
   events:['No events yet','Accepted decisions will appear here in time order.','dataset','Demo data']
 };
 if(page==='marks'&&v.rows.some(r=>r.state==='Returned'))content.marks=['First marks complete','There is returned work waiting for correction.','go:returned','Review corrections'];
 if(page==='review'&&v.rows.length)content.review=['Review queue clear',v.rows.some(r=>r.state==='Returned')?'The next review will appear when the instructor resubmits.':'New submissions will appear here. The event history contains the latest accepted changes.','go:events','See event history'];
 if(page==='returned'&&role()==='Registrar')content.returned=['No returns pending','A record stays here until the instructor submits a correction.','go:review','See review queue'];
 const [title,message,key,label]=content[page]||['No records','This view is empty.','go:dashboard','See dashboard'];
 return empty(RecordSets.labels[page][2],title,message,
  '<div class="empty-actions">'+button(key,label+icon('ArrowRight',16),'btn secondary')+button('refresh',icon('RefreshCw',15)+'Refresh','text-link')+'</div>');
}
function modules(v,d=readList(v)){
 listOffset=d.start;
 const narrowed=!!(listQuery||filter||rosterCourse||listOrder);
 const orderName=page==='events'?'Oldest first':d.cols.find(x=>x.id===listOrder.replace(/^-/,''))?.label;
 const applied=[rosterCourse,filter&&d.tabs.find(t=>t.value===filter)?.label,listOrder&&orderName+(page==='events'?'':listOrder.startsWith('-')?' ↓':' ↑')].filter(Boolean);
 const summary=applied.length?applied.join(' · '):'Search active';
 const chips=d.tabs.map(t=>button('filter:'+t.value,esc(t.label)+'<b>'+t.count+'</b>','tab',`aria-pressed="${t.value===filter}"`)).join('');
 const filters=chips||narrowed?`<div class="data-tabs">${narrowed?'<span class="filters-summary">'+esc(summary)+'</span>':''}<div class="tabs" role="group" aria-label="Filter list">${chips}</div>${narrowed?button('clear-list',icon('RotateCcw',14)+'Clear filters','text-link'):''}</div>`:'';
 const content=d.count?(page==='events'?history(d.rows.map(r=>r.record),true):recordTable(d)):
    (narrowed&&d.total?empty('Search','No matches',listQuery?'No results for “'+esc(listQuery.slice(0,65))+'”. Try another search or clear your filters.':'No records match the selected filters.',link('clear-list','Show all records')):emptyModule(v));
 return filters+content+(d.count?pager(d):'');
}
function listTools(v,d){
 const event=page==='events',staff=role()!=='Student'&&page!=='classes';
 const select=(id,title,options,value)=>`<select id="${id}" aria-label="${title}">${options.map(([key,label])=>`<option value="${key}" ${key===value?'selected':''}>${label}</option>`).join('')}</select>`;
 const sorts=event?[['','Newest first'],['oldest','Oldest first']]:[['','Default order'],...d.cols.filter(c=>c.id!=='action').flatMap(c=>[[c.id,c.label+' ↑'],['-'+c.id,c.label+' ↓']])];
 const switcher=event?'':`<div class="layout-switch" role="group" aria-label="Record layout">${['table','cards'].map((key,i)=>button('layout:'+key,icon(i?'LayoutDashboard':'ListTree',17)+(i?'Cards':'Table'),'view-mode',`aria-pressed="${cardMode()===!!i}"`)).join('')}</div>`;
 return `<div class="list-tools"><label class="search-field">${icon('Search',17)}<input type="search" aria-label="Search this list" id="list-query" value="${esc(listQuery)}" placeholder="${event?'Record or actor':staff?'Student or course':'Course or instructor'}"></label>
 ${button('refine',icon('SlidersHorizontal',16)+'Refine','btn secondary refine','aria-expanded="'+refineOpen+'" aria-controls="order-tools list-data"')}
 <div id="order-tools">${page==='roster'?select('roster-course','Select course',[['','All courses'],...v.offerings.map(c=>[keyOf(c),esc(classLabel(c))])],rosterCourse):''}
 ${select('list-order','Sort list',sorts,listOrder)}${switcher}</div></div>`;
}
function modulePage(v){
 const [name,description,ic]=RecordSets.labels[page],d=readList(v);
 if(page==='registrations'&&v.schedule?.plans.length&&!d.total)return regHead('My registrations',v.schedule.reserved?'Seats are reserved while the department reviews your request.':'No confirmed registrations this term.',link('go:adddrop','Add / drop'))+panel('Requests and decisions','',planRows(v.schedule,true),'reg-panel');
 if(!d.total)return `<div class="page-title"><h1>${pagesForRole()[page][1]}</h1></div>
  <section class="panel module blank-module" aria-label="${name}">${emptyModule(v)}</section>`;
 const help=page==='results'&&v.assessment?link('go:transcript','My transcript')+link('go:gpa','My GPA'):page==='registrations'&&v.schedule?link('go:adddrop','Add / drop'):page==='events'?link('go:review','Review queue'):page==='registrations'?link('go:courses','Browse courses'):page==='results'?link('go:registrations','My registrations'):page==='classes'?link('go:roster','Class lists'):'';
 const heading=`<div class="page-title module-heading"><div><h1>${pagesForRole()[page][1]}</h1><p>${description}</p></div>${help}</div>`;
 return heading+`<section class="panel module records-panel" data-refine="${refineOpen}" data-page="${page}" data-layout="${cardMode()?'cards':'table'}" aria-label="${name}">
   ${listTools(v,d)}<div id="list-data" aria-live="polite">${modules(v,d)}</div></section>`;
}
function refreshList(reset=true){
 if(reset)listOffset=0;
 const box=$('#list-data');
 if(box)box.innerHTML=modules(view());
}
function clearList(){
 refineOpen=false;listQuery='';rosterCourse='';listOrder='';filter='';listOffset=0;
}

function drawHistory(){
 try{window.history.replaceState({actor,page,filter,rosterCourse,mode},'')}catch{}
}

function closePage(){
 actionState=null;discarding=false;afterDiscard=null;
 PortalUI.closeAction();
}
function showPage(title,content,footer='',style=''){
 messages.replaceChildren();
 PortalUI.openAction(title,content,footer,style);
}
const cancel=()=>button('close','Cancel','btn secondary');
const primary=(id,title,ic='ArrowRight')=>button(id,title+icon(ic,16),'btn primary');
const note=(text,tone='blue')=>`<div class="note ${tone}">${esc(text)}</div>`;
const warn=text=>{
 const error=$('#error');
 if(error){error.textContent=text;if(text)error.scrollIntoView({block:'nearest'})}
};
const pair=(key,value)=>`<div class="pair"><dt>${key}</dt><dd>${value}</dd></div>`;
function navigate(id,param='',push=true){
 closePage();
 if(!Object.hasOwn(pagesForRole(),id))id='dashboard';
 clearList();receipt=null;
 if(id==='roster'&&param&&course(param)){rosterCourse=param;param='';}
 page=id;filter=param;
 if(push && location.hash!=='#'+page) {try{window.history.pushState({actor,page,filter,rosterCourse,mode},'','#'+page)}catch{}}
 else if(push)drawHistory();
 render();window.scrollTo(0,0);$('#main').focus({preventScroll:true});
}
function reloadDataset(){
 ++requestId;loadNow();messages.replaceChildren();
 navigate(startPage(),'',false);
 try{window.history.replaceState({actor,page,mode},'','#'+page)}catch{}
}
function identities(){
   parent.amsPortable.menu($('.identity'));
 }
// Record details and actions share the same role-scoped data as the list.
function recordPage(title,content,actions){
 showPage(title,content,actions,'record-page');
}
const sectionTitle=(ic,label)=>`<h3 class="sheet-heading">${icon(ic,17)}${label}</h3>`;
function subject(c,r){
 return `<div class="identity-tile">${square(c.icon,c.tone)}<div><small>${esc(classLabel(c))} · ${esc(c.termName||'Sample term')}</small><h3>${esc(c.title)}</h3></div></div>`+
   (r?`<div class="student-line">${avatar(r.student)}<div><b>${people[r.student].name}</b><small>Student · ${r.student}</small></div></div>`:'');
}
function progressBlock(total,filled){
 return `<div class="seat-block"><div><span>Class capacity</span><b>${filled} of ${total} filled</b></div>
  <div class="seat-track" aria-hidden="true"><span style="width:${filled/total*100}%"></span></div>
  <small>${total===filled?'No seats remaining':total-filled===1?'1 seat remaining':(total-filled)+' seats remaining'}</small></div>`;
}
function courseDialog(code){
 if(role()!=='Student')return;
 const {offerings,rows}=view(),c=offerings.find(x=>keyOf(x)===code);if(!c)return;
 const row=rows.find(r=>keyOf(r)===code),can=c.status==='Eligible',released=row?.state==='Published';
 const msg={Pending:c.blocked,Closed:c.blocked,Full:'All seats are taken. Choose another course.',Prerequisite:'You need a previous pass in '+c.prerequisite+'. Registering for it this term does not count as a pass.',
 Eligible:c.requiresBatch?'Select courses together in Add / drop to reach the term minimum of '+view().schedule.policy.minimum+' credits.':c.approval?'Your seat will be reserved until your department approves or rejects the request.':'This reserves one place in your name. We will check availability again before saving.'};
 const body=subject(c,row||{student:actor})+
   (row?`<div class="outcome-box ${released?'green':'blue'}">${icon(released?'GraduationCap':'BadgeCheck',26)}<div><small>${released?'Published result':'Seat confirmed'}</small><b>${released?row.mark+' / 100'+(row.grade?' · '+esc(row.grade):''):'Awaiting publication'}</b></div></div>`:'')+
   sectionTitle('BookOpen','Course information')+`<dl>${pair('Instructor',c.instructor?people[c.instructor].name+' · '+c.instructor:'Unassigned')}
   ${c.credits?pair('Credits',c.credits):''}
   ${view().schedule?pair('Sessions',esc(view().schedule.classes.filter(x=>x.offering===code).map(timetableLabel).join(' · ')||'Not scheduled')):''}
   ${pair('Prerequisite',c.prerequisite?c.prerequisite+(c.qualified?' · Met':' · Not met'):'None')}
   ${pair('Registration',row?badge('Registered'):can?badge('Eligible'):pill(c.pending?'Pending':c.blocked?'Closed':c.status==='Full'?'Full':'Prior pass needed','amber'))}</dl>`+
   (!row?progressBlock(c.capacity,c.capacity-c.left)+note(msg[c.status],can?'blue':'amber'):
    note(released?'This mark has been released to your student record.':'Your place is confirmed. A mark will appear after the Registrar releases it.'))+
   (row?.grade?partInfo(view().registry.results.find(x=>x.id===row.id).parts)+link('go:gpa','My GPA'):'')+(view().schedule?link('go:adddrop','Add / drop'):'');
 const action=c.pending?'go:adddrop':row?(page==='results'?'go:registrations':'go:results'):'go:courses:Eligible';
 if(c.requiresBatch)return recordPage('Course details',body,cancel()+primary('go:adddrop','Choose courses'));
 recordPage(can?'Confirm registration':row?(released?'Published result':'Registration details'):'Course details',body,can?cancel()+primary('commit',c.approval?'Request approval':'Confirm registration','Check'):
   button('close','Close','btn secondary')+primary(action,c.pending?'My requests':row?(page==='results'?'My registrations':'My results'):'Eligible courses'));
 actionState=can?{action:'register',code:c.code,offering:c.offering,series:snapshot.series}:null;
}
function classInfo(code){
 const v=view(),c=v.offerings.find(o=>keyOf(o)===code);
 if(!c||role()!=='Instructor')return;
 const enrolled=v.rows.filter(r=>keyOf(r)===code);
 const states=[['Registered','To mark'],['Returned','Returned'],['Submitted','Submitted'],['Published','Published']];
 recordPage('Class details',subject(c)+progressBlock(c.capacity,enrolled.length)+sectionTitle('ChartPie','Assessment status')+
  `<div class="class-actions">${states.map(([state,name])=>button('class-filter:'+code+':'+state,`<span class="swatch" style="background:var(--chart-${graphColor[state]})"></span>${name}<b>${enrolled.filter(r=>r.state===state).length}</b>${icon('ChevronRight',16)}`,'key')).join('')}</div>`+
  note('Open a status to filter the class list for '+c.code+'.'),button('close','Close','btn secondary')+primary('go:roster:'+keyOf(c),'Open class list'));
}
function context(r,comparison=false){
 return subject(course(keyOf(r)),r)+`<dl class="record-facts">${pair('Status',badge(r.state))}${pair('Version','v'+r.version)}
 ${r.mark!==null&&!comparison?pair('Current mark',`<b>${r.mark} / 100</b>`):''}</dl>`+
  (r.reason?note((r.state==='Returned'?'Review feedback · ':'Amendment · ')+r.reason,'amber'):'');
}
function recordDialog(id){
 if(role()==='Student')return;
 const r=rowById(id);if(!r)return;
 const events=view().events.filter(e=>e.id===id);
 const timeline=role()==='Registrar'?sectionTitle('History','Record history')+history(events):'';
 const action=role()==='Instructor'&&onGoing(r)?primary('mark:'+id,r.state==='Returned'?'Correct mark':'Enter mark','PenLine'):
   role()==='Instructor'&&r.released&&r.state==='Published'?primary('amend:'+id,'Request amendment'):
   role()==='Registrar'&&Model.reviewable(r)?primary('review:'+id,'Review submission'):'';
 const message={Registered:'The instructor can now enter a first mark.',Submitted:'The mark is awaiting a decision. Only a return allows a revision.',Returned:'The assigned instructor can revise and resubmit the mark.',Published:'Released to '+r.student+'. This result is locked.'};
 recordPage('Record details',context(r)+submissionHistory(r)+note(message[r.state],r.state==='Published'?'green':'blue')+timeline,
  button('close','Close','btn secondary')+action);
}
/* ACADEMIC_FORMS */
// Keep the original form in the DOM while asking about an unsent draft.
function requestClose(next){
 if(working)return;
 if(discarding){resumeEditing();return}
 const d=actionState;
 if(SupportUI.saving())return;
 if(!SupportUI.dirty()&&(!d||(!d.rawMark&&!d.draft&&!d.dirty))){closePage();next?.();return}
 afterDiscard=next;
 discarding=true;
 PortalUI.confirmDiscard(SupportUI.dirty()?'Your support message has not been sent.':d.dirty?'Your academic record changes have not been saved.':'The '+(d.action==='submit'?'mark':'return reason')+' you entered for '+d.record.code+' has not been sent.');
}
function resumeEditing(){
 discarding=false;afterDiscard=null;
 PortalUI.resumeEditing();
}
function fieldError(field,text){
 field.setAttribute('aria-invalid','true');
 const hint=$('#'+(field.id==='reason'?'reason-hint':'hint'));
 if(field.id==='mark')$('.mark-track span').style.width='0%';
 hint.className='invalid-mark';hint.textContent=text;
 field.focus({preventScroll:true});field.form.scrollIntoView({block:'nearest'});
}
function validateDraft(field){
 warn('');
 const mark=field.id==='mark';
 const d=actionState;
 if(mark)d.rawMark=field.value;else d.draft=field.value;
 const hint=$(mark?'#hint':'#reason-hint');
 try{
  if(mark){
   const n=Model.validateMark(field.value);
   $('.mark-track span').style.width=n+'%';
   hint.textContent='Valid mark · '+n+' / 100';
  }else{
   states.reason(field.value);
   hint.textContent='Required · '+field.value.length+' / '+Model.reasonLimit+' characters';
  }
  hint.className='valid-mark';field.removeAttribute('aria-invalid');
 }catch(e){
  if(mark)$('.mark-track span').style.width='0%';
  hint.className='invalid-mark';hint.textContent=e.message;
  field.setAttribute('aria-invalid','true');
 }
}

/* ACADEMIC_SAVES */
function demoData(){
 const picked=(id,txt,sub)=>button('mode:'+id,`<span class="left"><b>${txt}</b><small>${sub}</small></span>${icon(id===mode?'CircleCheck':'ChevronRight')}`,'person',id===mode?'data-current aria-current="true"':'');
 showPage('Demo data',`<p>Switch between two independent datasets. ${offline?'Each sample is stored separately in this browser when available.':'Each sample has its own SQLite database on this computer.'}</p>
 <div class="people">${picked('term','My sample','Starts empty. Follow the full registration process.')+picked('example','Worked example','Shows worked records for this account.')}</div>
 <p class="test-case">This classroom prototype uses fictional records. Log out to sign in with a different ID. Do not enter real student information.</p>`,
 (people[actor].role==='Registrar'?button('reset',icon('RotateCcw',16)+'Reset current dataset','btn secondary'):'')+button('close','Done','btn primary'));
}
function reset(){
 const label=mode==='term'?'My sample':'Worked example';
 showPage('Reset '+label+'?',`<p>This replaces registrations, results and support requests in “${label}”. ${offline?'':'Academic setup, student profiles and correction history stay in place. Timetables, clearance, grading policies and assessment components also remain. Submissions, amendment histories, notifications and their local copies are cleared. All term reservations and registrations are cleared and the original term becomes active.'} Export any needed evidence first. Accounts and the other dataset are preserved.</p>`,
 cancel()+button('reset-confirm','Reset dataset','btn danger'));
}
function act(a,b,c){
 if(discarding&&a!=='keep-editing'&&a!=='discard')return;
 switch(a){
  case 'grade-edit':if(view()?.assessment)assessmentSetup();break;
  case 'components':if(view()?.assessment)assessmentSetup(b);break;
  case 'amend':if(view()?.assessment)startMark(b,undefined,true);break;
  case 'add-part':case 'sample-parts':case 'remove-part':editRows(a,b);break;
  case 'registry':
   if(hasRegistry()&&view()?.registry)registryAction(b,c);
   else if(practiceRegistration()&&view()?.schedule&&['add','drop'].includes(b))schedulingAction(b,c);
   break;
  case 'retry-read':refreshView(true);break;
  case 'keep-editing':resumeEditing();break;
  case 'discard':{const next=afterDiscard;closePage();next?.();break}
  case 'check-draft':checkDraft();break;
  case 'review-draft':
   if(actionState.action==='submit'||actionState.action==='amend')startMark(actionState.id,actionState.rawMark,actionState.action==='amend',actionState);
   else review(actionState.id,actionState.draft);
   break;
  case 'class-info':classInfo(b);break;
  case 'class-filter':navigate('roster',b);filter=c;drawHistory();refreshList();break;
  case 'refine':
   refineOpen=!refineOpen;
   $('.records-panel').dataset.refine=String(refineOpen);
   $('[data-act="refine"]').setAttribute('aria-expanded',String(refineOpen));break;
  case 'layout':{
   layoutPreferences[actor+'-'+page]=b==='cards';
   const panel=$('.records-panel');panel.dataset.layout=b;
   for(const btn of panel.querySelectorAll('.view-mode'))btn.setAttribute('aria-pressed',String(btn.dataset.act==='layout:'+b));
   break;
  }
  case 'sort':{
   listOrder=listOrder===b?'-'+b:b;
   $('#list-order').value=listOrder;refreshList();$('[data-act="sort:'+b+'"]')?.focus({preventScroll:true});break;
  }
  case 'page-back':case 'page-next':{
   listOffset=Math.max(0,listOffset+(a==='page-next'?1:-1)*listLimit);
   refreshList(false);const data=$('#list-data');data.setAttribute('tabindex','-1');data.focus({preventScroll:true});
   data.scrollIntoView({block:'start'});break;
  }
  case 'find':findDialog();break;
  case 'preference':{
   const next=startPage()==='tasks'?'dashboard':'tasks';
   store(storageKey+'.start.'+actor,next);
   render();$('[data-act="preference"]').focus();flash(nav[role()][next][1]+' will open first for '+actor+'.');break;
  }
  case 'dismiss':receipt=null;render();$('#main').focus({preventScroll:true});break;
  case 'clear-list':clearList();drawHistory();render();$('#list-query')?.focus();break;
  case 'close':requestClose();break;
  case 'go':navigate(b,c);break;
  case 'filter':listOffset=0;filter=b;render();drawHistory();[...shell.querySelectorAll('.tab')].find(x=>x.getAttribute('aria-pressed')==='true')?.focus();break;
  case 'more':case 'drawer':PortalUI.openNavigation();break;
  case 'collapse':collapsed=!collapsed;store(storageKey+'.compact',String(collapsed));render();$('[data-act="collapse"]').focus();break;
  case 'theme':{const theme=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=theme;store(storageKey+'.theme',theme);render();$('[data-act="theme"]').focus();break;}
  case 'identity':identities();break;
  case 'course':courseDialog(b);break;
  case 'record':recordDialog(b);break;
  case 'pending-entry':
   if(role()==='Registrar')showPage('Awaiting mark entry',staffList(current().filter(r=>r.state==='Registered'),'roster'),button('close','Close','btn secondary'));
   break;
  case 'mark':startMark(b);break;
  case 'review':review(b);break;
  case 'edit':markForm();break;
  case 'back-review':reviewForm();break;
  case 'return':returnForm();break;
  case 'publish':publishForm();break;
  case 'commit':commit();break;
  case 'reload-review':render();review(b);break;
  case 'refresh':refreshView(true);break;
  case 'dataset':demoData();break;
  case 'mode':mode=b;reloadDataset();break;
  case 'export-damaged':exportDamaged();break;
  case 'reset':reset();break;
  case 'reset-confirm':resetSample();break;
 }
}
document.addEventListener('input',e=>{
 const f=e.target;
 if(f.form?.matches('#registry-form')&&actionState){actionState.dirty=true;refreshWeights()}
 if(f.form?.id==='score-form'){actionState.dirty=true;previewScores(false)}
 if(f.id==='jump-query'){updateSearch(f.value);return;}
 if(f.id==='list-query'){listQuery=f.value;refreshList();return;}
 if(f.id==='roster-course'){rosterCourse=f.value;drawHistory();refreshList();return;}
 if(f.id==='page-limit'){listLimit=Number(f.value);refreshList();$('#page-limit')?.focus();return;}
 if(f.id==='list-order'){listOrder=f.value;refreshList();return;}
 if(f.id==='reason'||f.id==='mark')validateDraft(f);
});
document.addEventListener('click',e=>{
 if(working)return;
 const trigger=e.target.closest('[data-act],[data-drill]');
 if(!trigger)return;
 const args=(trigger.dataset.act||trigger.dataset.drill).split(':');
 if(!trigger.closest('#pop')&&!['identity','collapse','theme','more','drawer'].includes(args[0])){
   PortalUI.leaveAccount();
   if(!actionPage.hidden)return requestClose(()=>act(...args));
 }
 act(...args);
});
actionPage.addEventListener('submit',e=>{
 e.preventDefault();if(working)return;
 if(e.target.matches('#registry-form'))saveRegistry(e.target);
 if(e.target.id==='mark-form')confirmMark();
 if(e.target.id==='score-form')previewScores(true);
 if(e.target.id==='return-form')checkReturn();
});
channel?.addEventListener('message',e=>{
 if(working||e.data?.dataset!==dataset())return;
 if(e.data.reset){
  refreshView(true);flash('This sample was reset. Previous forms were cleared.','blue');return;
 }
 // An open form keeps its original version until the user submits it.
 if(!actionPage.hidden)return;
 refreshView(true);
});
window.addEventListener('popstate',e=>{
 if(working||discarding||!actionPage.hidden&&(actionState?.rawMark||actionState?.draft||actionState?.dirty||SupportUI.dirty()||SupportUI.saving())){
  if(!working&&!discarding)requestClose();
  drawHistory();return;
 }
 const st=e.state;
 const same=st?.actor===actor&&st.mode===mode;
 navigate(same?st.page:startPage(),same?st.filter:'',false);
 if(same&&page==='roster'&&st.rosterCourse){rosterCourse=st.rosterCourse;render();}
});
drawHistory();loadNow();render();
})();
