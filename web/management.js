// Staff portals use the same navigation, dashboard and charts as the academic portals.
(()=>{
'use strict';
const {esc,icon,pill,square,button,link,empty,panel}=PortalUI;
const shell=parent.amsPortable;
const route=new URLSearchParams(shell.search);
const me=shell.who(), admin=me.role==='Administrator';
let supportDataset=admin&&route.get('dataset')==='example'?'example':'sample';
const $=id=>document.getElementById(id);
const root=$('shell'),actionPage=PortalUI.actionPage;
const pages={
  dashboard:['LayoutDashboard','Dashboard'],inbox:['Inbox','Inbox'],support:SupportUI.page,
  ...(admin?{accounts:['Users','Accounts'],events:['History','Activity log']}:
    {reports:['ChartColumn','Reports'],staff:['Users','Instructors'],offerings:['BookOpen','Course offerings'],requests:['ClipboardCheck','Registrations'],approvals:['GraduationCap','Result approvals']})
};
const groups=admin?[['Overview','dashboard'],['Administration','accounts','events']]:
  [['Overview','dashboard','inbox'],['Department','staff','offerings','requests','approvals','reports']];
const quick=[['dashboard','Home'],...(admin?[['accounts','Accounts'],['events','Activity']]:
  [['staff','Instructors'],['offerings','Courses']])];
const tones=['blue','teal','purple','amber','gray'];
const initials=p=>p.name.trim().split(/\s+/).slice(0,2).map(n=>n[0]).join('');
const roleTones={Student:'blue',Instructor:'teal',Registrar:'amber',Administrator:'purple','Head of Department':'teal'};
const avatar=p=>`<span class="avatar ${roleTones[p.role]||'teal'}" aria-hidden="true">${esc(initials(p))}</span>`;
const time=x=>new Date(x.time).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'});
const status=active=>pill(active?'Active':'Inactive',active?'green':'gray');
const courseName=c=>c.code+' · '+c.title;
const instructor=id=>data.staff.find(x=>x.id===id)?.name||'Unassigned';
const assigned=id=>data.offerings.filter(c=>c.instructor===id);
const optionList=entries=>entries.map(([value,label])=>`<option value="${esc(value)}">${esc(label)}</option>`).join('');
const state=()=>({page,query,filter,role,offset});
let data,page='dashboard',pending=false,loadError='',onSave,noticeTimer;
let query='',filter='',role='',offset=0;
let dirty=false,afterDiscard=null;
const limit=10;
document.documentElement.dataset.theme=shell.prefs().theme;
PortalUI.bindChart(root);

function sidebar(){
  const utilities=SupportUI.link(page)+button('refresh',icon('RefreshCw',20)+'<span>Refresh records</span>','nav-btn','aria-label="Refresh records"');
  const count=admin||!data?0:new Set(data.requests.filter(r=>r.status==='Pending'&&!r.decision).map(r=>r.id)).size;
  const approvals=admin||!data?0:data.results.filter(r=>!r.submission.decisions.length).length;
  return PortalUI.sidebar(pages,groups,page,{requests:count,approvals},utilities);
}
function render(){
  shell.rememberPage(page,page==='support'?supportDataset:'sample');
  const content=loadError?panel('Records unavailable','',empty('CircleAlert','Could not refresh records',esc(loadError),link('refresh','Try again'))):
    !data?'<div class="opening" role="status">Loading records…</div>':page==='dashboard'?dashboard():page==='requests'?registrations():page==='approvals'?approvalPage():page==='support'?SupportUI.opening:ReportUI.supports(page)?ReportUI.opening(page):listPage();
  PortalUI.frame({shell:root,roleName:me.role,title:pages[page][1],menu:sidebar(),
    quick:PortalUI.dock(pages,page,quick),collapsed:shell.prefs().compact,person:me,id:me.id,
    context:admin?'Account administration':data?.title||me.role,contextIcon:admin?'ShieldCheck':'Building2',
    portrait:avatar(me),content,disabled:!data||!!loadError});
  if(data&&!loadError){
    ReportUI.mount(page,data);
    if(page==='support')SupportUI.mount(supportDataset,data,dataset=>{
      supportDataset=dataset;
      shell.rememberPage('support',dataset);
    });
  }
  if($('search')){
    $('search').value=query;
    $('filter').value=filter;
    if($('role-filter'))$('role-filter').value=role;
    renderRows();
  }
}
function notice(message){
  clearTimeout(noticeTimer);
  $('messages').innerHTML='<span>'+icon('CircleCheck')+esc(message)+'</span>';
  noticeTimer=setTimeout(()=>$('messages').replaceChildren(),3300);
}
function go(next,selection='',restore=null){
  if(!Object.hasOwn(pages,next))return;
  if(page==='support')SupportUI.reset();
  page=next;
  query=restore?.query||'';
  role=restore?.role||'';
  filter=restore?.filter||selection;
  if(next==='accounts'&&/^r\d+$/.test(selection)){
    role=data.roles[Number(selection.slice(1))]||'';
    filter='';
  }
  offset=restore?.offset||0;
  if(!restore)remember(true);
  render();
  window.scrollTo(0,0);
  $('main').focus({preventScroll:true});
}
function changes(details){
  return Object.entries(details).map(([key,value])=>{
    const format=v=>key==='active'?(v?'Active':'Inactive'):esc(v||'—');
    return esc(key[0].toUpperCase()+key.slice(1))+' '+(Array.isArray(value)?value.map(format).join(' → '):format(value));
  }).join('<br>');
}
function dashboard(){
  const base={role:me.role,portrait:avatar(me),first:me.name.split(/\s+/)[0]};
  if(admin){
    const active=data.accounts.filter(x=>x.active).length;
    const series=data.roles.map((label,i)=>({value:'r'+i,label,n:data.accounts.filter(x=>x.role===label).length}));
    const colors=Object.fromEntries(series.map((x,i)=>[x.value,tones[i%tones.length]]));
    const names=new Map(data.accounts.map(p=>[p.id,p.name]));
    const recent=data.events.slice(0,4).map(x=>`
      <div class="row overview-row"><div class="name-block">${square(x.action==='Deactivated'?'LockKeyhole':'UserRoundCog',x.action==='Deactivated'?'amber':'blue')}
      <div><h3>${esc(names.get(x.target)||x.target)} · ${esc(x.action)}</h3><small>${esc(x.target)} · ${time(x)}</small></div></div>
      ${button('event:'+x.seq,icon('ChevronRight'),'iconbtn','aria-label="Activity details for '+esc(x.target)+'"')}</div>`).join('');
    return PortalUI.dashboard({...base,context:'Account administration',contextIcon:'ShieldCheck',
      summary:'Manage sign-in access, assign roles and review account changes.',
      actions:button('go:accounts','View accounts'+icon('ArrowRight',17),'btn primary')+
        button('create',icon('Plus',17)+'Create account','btn ghost','id="add"'),
      stats:[['Users','blue','Total accounts',data.accounts.length,'accounts'],['UserRoundCheck','teal','Active',active,'accounts:active'],
        ['LockKeyhole','amber','Inactive',data.accounts.length-active,'accounts:inactive']],
      hints:['All roles','Access enabled','Access disabled'],
      left:panel('Recent activity',link('go:events','View log'),recent||empty('History','No changes yet','New account changes will appear here.')),
      right:PortalUI.chart('Accounts by role',series,data.accounts.length,'Accounts',key=>'go:accounts:'+key,colors)
    });
  }
  const courses=data.offerings,used=courses.reduce((n,c)=>n+c.enrolled,0);
  const reviews=data.results.filter(r=>!r.submission.decisions.length).length;
  const held=courses.reduce((n,c)=>n+c.pending,0);
  const total=courses.reduce((n,c)=>n+c.capacity,0);
  const rows=courses.slice(0,4).map(c=>`
    <div class="row overview-row"><div class="name-block">${square('BookOpen','blue')}
      <div><h3>${esc(c.title)}</h3><small>${esc(c.code)} · ${esc(c.section)} · ${esc(instructor(c.instructor))}</small></div></div>
      <div class="row-actions">${pill(c.enrolled+' / '+c.capacity+' enrolled'+(c.pending?' · '+c.pending+' pending':''),'teal')}
       ${action('offering',c.id,'View')}</div></div>`).join('');
  const teaching=data.staff.slice(0,2).map(p=>`
    <div class="row overview-row"><div class="name-block">${avatar(p)}
      <div><h3>${esc(p.name)}</h3><small>${esc(assigned(p.id).map(c=>c.code).join(', ')||'No courses assigned')}</small></div></div>
      ${action('staff',p.id,'View')}</div>`).join('');
  const preview=teaching?`<div class="subsection"><h3>Instructors</h3>${teaching}</div>`:'';
  return PortalUI.dashboard({...base,context:data.title,contextIcon:'Building2',
    summary:reviews?reviews+(reviews===1?' result needs':' results need')+(shell.offline?' your review in My sample.':' department approval before the Registrar can publish.'):held?'Review registration requests and monitor reserved seats in your department.':'Review instructor assignments and monitor enrolment across your department.',
    actions:(reviews?button('go:approvals','Review results'+icon('ArrowRight',17),'btn primary'):held?button('go:requests','Registrations'+icon('ArrowRight',17),'btn primary'):
      button('go:offerings','View courses'+icon('ArrowRight',17),'btn primary'))+
      button('go:staff',icon('Users',17)+'Instructors','btn ghost'),
    stats:[['Users','blue','Instructors',data.staff.length,'staff'],['BookOpen','teal','Course offerings',courses.length,'offerings'],
      ['GraduationCap','purple','Enrolments',used,'offerings:enrolled']],
    hints:[data.staff.filter(x=>x.active).length+' active','Current term',total-used-held+' seats open'],
    left:panel('Course offerings',link('go:offerings','View all'),(rows||empty('BookOpen','No offerings','No courses are listed for this term.'))+preview),
    right:total?PortalUI.chart('Seat availability',[{value:'enrolled',label:'Enrolled',n:used},{value:'open',label:'Available',n:total-used-held},...(held?[{value:'pending',label:'Pending',n:held}]:[])],
      total,'Seats',key=>key==='pending'?'go:requests':'go:offerings:'+key,{enrolled:'blue',open:'teal',pending:'amber'}):
      panel('Seat availability','',empty('GraduationCap','No seats listed','Capacity will appear with the course offerings.'))
  });
}
function approvalPage(){
  const body=data.results.map(r=>{
    const s=r.submission,approved=s.decisions.length>0;
    const title=r.student+' · '+r.name;
    const summary=r.code+' · '+r.section+' · v'+r.version+(s.amendment?' · Amendment':'');
    return '<div class="row overview-row"><div class="name-block">'+square('ClipboardCheck')+
      '<div><h3>'+esc(title)+'</h3><small>'+esc(summary)+'</small></div></div><div class="row-actions">'+
      '<b>'+esc(s.total+' · '+s.grade)+'</b>'+pill(approved?'With Registrar':'Awaiting review',approved?'green':'amber')+
      button('result:'+r.id,approved?'Details':'Review','btn tint')+'</div></div>';
  }).join('');
  return '<div class="page-title directory-title"><div><h1>Result approvals</h1><p>'+esc(data.title)+' · Current term</p></div>'+
    button('refresh',icon('RefreshCw',16)+'Refresh','btn secondary')+'</div>'+
    panel('Submitted results','',body||empty('ClipboardCheck','No submissions','Results from your department will appear here for review.'));
}
function reviewResult(id){
  const r=data.results.find(x=>x.id===id);
  if(!r)return;
  const s=r.submission,decision=s.decisions[0];
  const fields='<div class="identity-tile">'+square('GraduationCap')+'<div><small>'+esc(r.student+' · '+r.name+' · Section '+r.section)+'</small>'+
    '<h3>'+esc(r.code+' · '+r.title)+'</h3></div></div>'+
    '<ul class="registration-classes">'+s.parts.map(x=>'<li>'+esc(x.name+' · '+x.score+' / '+x.maximum+' · '+x.weight+'%')+'</li>').join('')+'</ul>'+
    '<h3>'+esc(s.total+' / 100 · '+s.grade+' · Scale v'+s.scale)+'</h3>'+
    '<p>'+esc('Submission v'+r.version+' · '+(s.actor||'Imported result')+(s.submitted?' · '+time({time:s.submitted}):''))+'</p>'+
    (s.amendment?'<p><b>Amendment to '+r.previous+' / 100</b> · '+esc(s.amendment)+'</p>':'');
  if(decision)return showPage('Department approval',fields+'<p>'+esc('Approved by '+decision.actor+' · '+decision.note)+'</p><p>Waiting for the Registrar to release this version.</p>');
  showPage('Review result',fields+
    '<label>Decision<select id="result-decision" required><option value="">Choose a decision</option><option value="Approved">Approve for Registrar review</option><option value="Returned">Return to instructor</option></select></label>'+
    '<label>Review note<input required maxlength="300" id="result-note" placeholder="Explain your decision to the instructor and Registrar"></label>',
    'Save decision',()=>request({action:'result',series:data.series,id,version:r.version,decision:$('result-decision').value,reason:$('result-note').value}));
}
function registrations(){
  const requests=new Map();
  for(const x of data.requests){
    if(!requests.has(x.id))requests.set(x.id,{...x,classes:[]});
    requests.get(x.id).classes.push(x.code+' · '+x.section);
  }
  const body=[...requests.values()].map(x=>{
    const review=x.status==='Pending'&&!x.decision;
    const status=x.decision&&x.status==='Pending'?'Awaiting other departments':x.status;
    return `<div class="row overview-row"><div class="name-block">${square('ClipboardCheck')}
      <div><h3>${esc(x.name)} · ${esc(x.student)}</h3><small>${esc(x.classes.join(', '))} · #${x.id}</small>
      ${x.reason?'<small>'+esc(x.decision+' · '+x.reason)+'</small>':''}</div></div><div class="row-actions">
      ${pill(status,x.status==='Approved'?'green':x.status==='Pending'?'amber':'gray')}
      ${review?button('decide:'+x.id,'Review','btn tint'):''}</div></div>`;
  }).join('');
  return `<div class="page-title directory-title"><div><h1>Registrations</h1><p>${esc(data.title)} · Current term</p></div>
    ${button('refresh',icon('RefreshCw',16)+'Refresh','btn secondary')}</div>`+
    panel(shell.offline?'Confirmed registrations':'Registration requests','',body||empty('ClipboardCheck',shell.offline?'No registrations yet':'No requests yet',
      shell.offline?'Students who register for this department in My sample appear here.':'Students who need department approval will appear here.'));
}
function decide(id){
  const items=data.requests.filter(r=>r.id===Number(id));
  const first=items[0];
  if(!first||first.status!=='Pending'||first.decision)return;
  showPage('Review registration',`<div class="identity-tile">${square('UserRound')}<div><small>Request #${first.id} · ${esc(first.student)}</small>
    <h3>${esc(first.name)}</h3></div></div><ul class="registration-classes">${items.map(x=>'<li>'+esc(x.code+' · '+x.title+' · Section '+x.section)+'</li>').join('')}</ul>
    <p>Each department reviews its own sections. All must approve before registration. Rejecting the request releases every reserved seat.</p>
    <label>Decision<select id="decision" required><option value="">Choose a decision</option><option value="Approved">Approve</option><option value="Rejected">Reject</option></select></label>
    <label>Note to student<input id="decision-note" maxlength="400" required></label>`,'Save decision',
    ()=>request({action:'decide',id:first.id,series:data.series,decision:$('decision').value,reason:$('decision-note').value}));
}
function listPage(){
  const heading={accounts:'Account directory',events:'Activity log',staff:'Instructors',offerings:'Course offerings'}[page];
  const sub={accounts:'Manage account access, roles and department assignments.',
    events:'Review the latest 100 account changes. Times are shown in your local time zone.',
    staff:data.title+' · Instructor assignments',offerings:data.title+' · Current term'}[page];
  const add=page==='accounts'?button('create',icon('Plus',18)+'Create account','btn primary','id="add"'):'';
  const filters=page==='events'?[['','All actions'],...Array.from(new Set(data.events.map(x=>x.action)),x=>[x,x])]:
    page==='offerings'?[['','All offerings'],['open','Seats available'],['enrolled','With enrolments'],['unassigned','Unassigned']]:
    [['','All statuses'],['active','Active'],['inactive','Inactive']];
  return `<div class="page-title directory-title"><div><h1 id="title">${heading}</h1><p>${esc(sub)}</p></div>${add}</div>
    <section class="panel directory" aria-label="${heading}">
      <div class="list-tools">
        <label class="search-field">${icon('Search',18)}<input id="search" type="search" placeholder="Search ${pages[page][1].toLowerCase()}" aria-label="Search records"></label>
        ${page==='accounts'?'<select id="role-filter" aria-label="Filter by role">'+optionList([['','All roles'],...data.roles.map(r=>[r,r])])+'</select>':''}
        <select id="filter" aria-label="Filter records">${optionList(filters)}</select>
        ${button('refresh',icon('RefreshCw',17),'iconbtn','id="reload" aria-label="Refresh records" title="Refresh records"')}
      </div>
      <div id="records"></div><div id="pagination"></div>
    </section>`;
}
function action(op,id,label){
  return `<button type="button" class="btn ${op==='recovery'?'secondary':'tint'}" data-op="${op}" data-id="${esc(id)}" aria-label="${label} ${esc(id)}">${label}</button>`;
}
function rowData(x){
  const name=x.name&&`<div class="name-block">${avatar(x)}<div><b>${esc(x.name)}</b><small>${esc(x.id)}${x.email?' · '+esc(x.email):''}</small></div></div>`;
  if(page==='accounts')return [name,esc(x.role),esc(x.department||'—'),status(x.active),
    action('edit',x.id,'Edit')+(x.active&&!shell.offline?action('recovery',x.id,'Recovery link'):'')];
  if(page==='events')return [time(x),esc(x.actor),esc(x.target),esc(x.action),changes(x.details)||'—',
    button('event:'+x.seq,'View','btn tint','aria-label="View '+esc(x.action)+' activity for '+esc(x.target)+'"')];
  if(page==='staff')return [name,status(x.active),assigned(x.id).map(c=>esc(c.code)).join(', ')||'None',action('staff',x.id,'View')];
  return [`<div><b>${esc(x.title)}</b><small>${esc(x.code)}</small></div>`,
    esc(x.term)+' · '+esc(x.section),esc(instructor(x.instructor)),x.enrolled+' / '+x.capacity,action('offering',x.id,'View')];
}
function matches(x){
  if(role&&x.role!==role)return false;
  if(filter){
    if(page==='events'&&x.action!==filter)return false;
    if(['accounts','staff'].includes(page)&&!!x.active!==(filter==='active'))return false;
    if(filter==='open'&&x.enrolled+x.pending>=x.capacity||filter==='enrolled'&&!x.enrolled||filter==='unassigned'&&x.instructor)return false;
  }
  const fields=page==='events'?[time(x),x.actor,x.target,x.action,changes(x.details)]:
    page==='accounts'?[x.name,x.id,x.role,x.department,x.email]:page==='staff'?[x.name,x.id,...assigned(x.id).map(courseName)]:
    [x.code,x.title,x.section,x.term,x.instructor,instructor(x.instructor)];
  return fields.join(' ').toLowerCase().includes(query.trim().toLowerCase());
}
function renderRows(){
  const rows=data[page].filter(matches);
  if(offset>=rows.length)offset=Math.max(0,Math.floor((rows.length-1)/limit)*limit);
  const columns={accounts:['Account','Role','Department','Status','Actions'],
    events:['When','Changed by','Account','Activity','Details','Actions'],
    staff:['Instructor','Status','Assigned courses','Actions'],offerings:['Course','Section','Instructor','Enrolled','Actions']}[page];
  const body=rows.slice(offset,offset+limit).map(x=>'<tr>'+rowData(x).map((html,i)=>
    `<td data-label="${columns[i]}" class="${columns[i]==='Actions'?'actions':''}"><div>${html}</div></td>`).join('')+'</tr>').join('');
  $('records').innerHTML=body?'<table><thead><tr>'+columns.map(c=>'<th scope="col">'+c+'</th>').join('')+
    '</tr></thead><tbody>'+body+'</tbody></table>':empty('Search','No matching records','Try another search or change your filters.',link('clear','Clear filters'));
  const step=(key,label,disabled)=>button(key,label,'btn secondary',disabled?'disabled':'');
  $('pagination').innerHTML=`<span id="status" role="status">${rows.length?offset+1+'–'+Math.min(rows.length,offset+limit):'0'} of ${rows.length} records</span>`+
    (rows.length>limit?step('prev','Previous',!offset)+step('next','Next',offset+limit>=rows.length):'');
  remember();
}

function remember(push=false){
  try{
    if(push)history.pushState(state(),'','#'+page);
    else history.replaceState(state(),'');
  }catch{} // Embedded documents can restrict history writes.
}
function showPage(title,html,submit='',save=null,style='record-page'){
  dirty=false;
  onSave=save;
  const footer=style==='record-page'?button('close',save?'Cancel':'Close','btn secondary','id="cancel"')+
    (save?'<button type="submit" id="save" form="editor" class="btn primary">'+submit+'</button>':''):'';
  const fields='<div id="fields">'+html+'</div>';
  PortalUI.openAction(esc(title),save?'<form id="editor">'+fields+'</form>':fields,footer,style);
}
function closePage(){
  PortalUI.closeAction();
  dirty=false;
  onSave=afterDiscard=null;
}
function requestClose(next){
  if(SupportUI.saving())return;
  if(!dirty&&!SupportUI.dirty()){closePage();next();return}
  if(afterDiscard){
    afterDiscard=null;
    PortalUI.resumeEditing();
    return;
  }
  afterDiscard=next;
  PortalUI.confirmDiscard('Your changes have not been saved.');
}
actionPage.addEventListener('input',e=>{if(e.target.form?.id==='editor')dirty=true});
actionPage.addEventListener('submit',e=>{e.preventDefault();if(!pending)onSave?.()});
function showLink(id,key){
  const link=parent.location.origin+'/#reset='+encodeURIComponent(key);
  showPage('Password link for '+id,`<p>Share this link privately with the account holder on this computer. It works once, for 15 minutes or until the server stops.</p>
    <label>Recovery link<input id="link" readonly></label><p id="copied" role="status">Copy the link before leaving this page.</p>
    <button type="button" id="copy" class="btn tint">Copy link</button>`);
  $('link').value=link;
  $('copy').onclick=async()=>{
    $('link').select();
    try{await navigator.clipboard.writeText(link);$('copied').textContent='Link copied.'}
    catch{$('copied').textContent='Press Ctrl+C or use your device’s Copy command.'}
  };
}
function edit(person){
  const p=person||{}, self=p.id===me.id;
  showPage(person?'Edit account':'Create account',`
    <label>Account ID<input id="account-id" required maxlength="20" minlength="3" pattern="[a-zA-Z][a-zA-Z0-9]{2,19}" value="${esc(p.id)}" ${person?'readonly':''}></label>
    <label>Full name<input id="name" required maxlength="80" value="${esc(p.name)}"></label>
    <label>Email address${person&&!p.email?' (optional)':''}<input id="email" type="email" autocomplete="off" maxlength="160" ${person&&!p.email?'':'required'} value="${esc(p.email)}"></label>
    ${person||shell.offline?'':'<label>Initial password<input id="initial-password" type="password" autocomplete="new-password" minlength="8" maxlength="72" required placeholder="At least 8 characters"></label>'}
    <label>Role<select id="role" ${self||(shell.offline&&person)?'disabled':''}>${optionList(data.roles.map(r=>[r,r]))}</select></label>
    <label id="dept-field">Department<select id="dept" required><option value="">Choose department</option>${optionList(Object.entries(data.departments))}</select></label>
    ${person?'<label class="toggle"><input type="checkbox" id="active" '+(p.active?'checked ':'')+(self?'disabled':'')+'>Active account</label>':''}
    <p>${shell.offline?'Fictional accounts only. Use this browser’s offline sign-in and the initial password AMSdemo7. Roles stay fixed after creation.':person?'Saving changes ends this account’s sessions and cancels unused links.':'Give the account holder their email and initial password privately. They can change the password after signing in.'}</p>`,
    person?'Save changes':'Create account',()=>request({
      action:person?'edit':'create',id:$('account-id').value.trim().toUpperCase(),revision:p.revision,
      password:person||shell.offline?undefined:$('initial-password').value,
      name:$('name').value.trim(),email:$('email').value.trim(),role:$('role').value,
      department:$('dept').disabled?(shell.offline?p.department||null:null):$('dept').value||null,active:person?$('active').checked:true
    }));
  $('role').value=p.role||'Student';
  $('dept').value=p.department||'';
  $('role').onchange=()=>{
    const hide=['Registrar','Administrator'].includes($('role').value);
    $('dept-field').hidden=hide;
    $('dept').disabled=hide;
  };
  $('role').onchange();
  if(shell.offline&&person&&['Instructor','Head of Department'].includes(p.role))$('dept').disabled=true;
}
function detail(kind,x){
  const pairs=kind==='staff'?[['Account',x.id],['Status',x.active?'Active':'Inactive'],
    ['Assigned courses',assigned(x.id).map(courseName).join(', ')||'None']]:
    [['Course',x.code],['Term',x.term],['Section',x.section],['Instructor',instructor(x.instructor)],
     ['Enrolments',x.enrolled+' of '+x.capacity],['Pending reservations',x.pending]];
  showPage(kind==='staff'?'Instructor details':'Course details','<div class="identity-tile">'+square(kind==='staff'?'UserRound':'BookOpen')+
    '<div><small>'+esc(data.title)+'</small><h3>'+esc(x.name||x.title)+'</h3></div></div><dl>'+pairs.map(([k,v])=>`<div class="pair"><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('')+'</dl>');
}
function showEvent(seq){
  const x=data.events.find(row=>row.seq===Number(seq));
  if(!x)return;
  showPage('Account activity',`<div class="identity-tile">${square('History')}
    <div><small>${time(x)}</small><h3>${esc(x.action)} · ${esc(x.target)}</h3></div></div>
    <dl><div class="pair"><dt>Changed by</dt><dd>${esc(x.actor)}</dd></div></dl>
    <p>${changes(x.details)}</p>`);
}
function record(op,id){
  if(!admin)return request({action:op,id});
  const person=data.accounts.find(p=>p.id===id);
  if(!person)return;
  if(op==='edit')return edit(person);
  showPage('Issue recovery link?',`<p>Create a single-use link for ${esc(person.name)} (${esc(id)}). This replaces any earlier link.</p>`,
    'Issue link',()=>request({action:'recovery',id,revision:person.revision}));
}
async function request(msg){
  if(pending)return;
  pending=true;
  const save=$('save');
  if(save)save.disabled=true;
  root.setAttribute('aria-busy','true');
  try{
    const response=await shell.api(admin?'/admin':'/department',{method:'POST',body:JSON.stringify(msg)});
    const result=await response.json();
    if(!response.ok)throw Error(result.error||'Request failed. Refresh records and try again.');
    loadError='';
    if(result.record)return detail(msg.action,result.record);
    const {resetToken,...view}=result;
    data=view;
    if(msg.action==='create'){
      closePage();
      go('accounts');
    }else render();
    if(msg.action==='result'){
      closePage();
      notice(msg.decision==='Approved'?'Result sent to the Registrar.':'Result returned to the instructor.');
    }else if(msg.action==='decide'){
      closePage();
      notice('Decision saved for request #'+msg.id+'.');
    }else if(resetToken)showLink(msg.id,resetToken);
    else if(msg.action==='create'){
      notice('Account created for '+msg.id+'.');
    }else if(msg.action==='edit'){
      closePage();
      if(msg.id===me.id&&!shell.offline)return parent.location.reload();
      notice('Changes saved for '+msg.id+'.');
    }else if(msg.action==='view'&&msg.refresh)notice('Records refreshed.');
  }catch(e){
    if(!actionPage.hidden){
      $('error').textContent=e.message;
      $('error').scrollIntoView({block:'nearest'});
    }else{
      loadError=e.message;
      render();
    }
  }finally{
    pending=false;
    root.removeAttribute('aria-busy');
    if(save)save.disabled=false;
  }
}
function refresh(){
  if(actionPage.hidden)request({action:'view',refresh:!!data});
}
function find(){
  showPage('Search this portal',`<div class="search-field">${icon('Search',20)}
    <input type="search" id="jump-query" aria-label="Search pages and records" placeholder="${admin?'Find an account or page':'Find an instructor, course or page'}"></div>
    <small class="find-hint">${esc(me.id)} · ${esc(me.role)} portal</small><div id="found"></div>`,'',null,'finder');
  results('');
}
function results(value){
  const all=Object.entries(pages).map(([key,[art,title]])=>({action:'go:'+key,title,hint:'Open page',icon:art,kind:'Pages'}));
  if(admin){
    for(const person of data.accounts)all.push({action:'edit:'+person.id,icon:'UserRound',title:person.name,
      hint:person.id+' · '+person.role,kind:'Accounts'});
  }else{
    for(const p of data.staff)all.push({action:'staff:'+p.id,icon:'UserRound',title:p.name,hint:p.id,kind:'Instructors'});
    for(const c of data.offerings)all.push({action:'offering:'+c.id,icon:'BookOpen',title:c.title,hint:c.code+' · '+c.section+' · '+instructor(c.instructor),kind:'Course offerings'});
  }
  const q=value.trim().toLowerCase();
  $('found').innerHTML=PortalUI.finderResults(all.filter(x=>(x.title+' '+x.hint).toLowerCase().includes(q)));
}
function run(action,trigger){
  if(pending)return;
  const [key,id,selection]=action.split(':');
  if(key==='keep-editing'){afterDiscard=null;PortalUI.resumeEditing();return}
  if(key==='discard'){const next=afterDiscard;closePage();next?.();return}
  if(!['theme','collapse','identity','more','drawer'].includes(key)){
    PortalUI.leaveAccount();
    if(!actionPage.hidden)return requestClose(()=>run(action,trigger));
  }
  switch(key){
    case 'close':break;
    case 'drawer':case 'more':PortalUI.openNavigation();break;
    case 'find':find();break;
    case 'go':go(id,selection);break;
    case 'prev':case 'next':
      offset+=key==='prev'?-limit:limit;
      renderRows();
      $('main').focus();
      window.scrollTo(0,0);
      break;
    case 'clear':go(page);break;
    case 'refresh':refresh();break;
    case 'create':edit();break;
    case 'event':showEvent(id);break;
    case 'result':if(!admin)reviewResult(id);break;
    case 'decide':if(!admin)decide(id);break;
    case 'edit':case 'staff':case 'offering':record(key,id);break;
    case 'theme':case 'collapse':
      shell.savePrefs(key==='theme'?{theme:shell.prefs().theme==='dark'?'light':'dark'}:{compact:!shell.prefs().compact});
      render();
      document.querySelector('[data-act="'+key+'"]').focus({preventScroll:true});
      break;
    case 'identity':shell.menu(trigger);break;
  }
}
document.addEventListener('click',e=>{
  const op=e.target.closest('[data-op]');
  if(op&&!pending)return record(op.dataset.op,op.dataset.id);
  const trigger=e.target.closest('[data-act],[data-drill]');
  if(trigger)run(trigger.dataset.act||trigger.dataset.drill,trigger);
});
document.addEventListener('input',e=>{
  if(e.target.id==='jump-query')return results(e.target.value);
  if(e.target.id!=='search')return;
  query=e.target.value;
  offset=0;
  renderRows();
});
document.addEventListener('change',e=>{
  if(!['filter','role-filter'].includes(e.target.id))return;
  filter=$('filter').value;
  role=$('role-filter')?.value||'';
  offset=0;
  renderRows();
});
document.addEventListener('keydown',e=>{
  if(!pending)PortalUI.actionKeys(e,()=>run('close'));
  if(data&&!loadError&&!pending)PortalUI.finderKeys(e,find);
});
window.addEventListener('ams-refresh',()=>run('refresh'));
window.addEventListener('popstate',e=>{
  if(pending)return;
  requestClose(()=>{if(e.state?.page)go(e.state.page,'',e.state)});
});
if(Object.hasOwn(pages,route.get('page')))page=route.get('page');
remember();
render();
refresh();
})();
