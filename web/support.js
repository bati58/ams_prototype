// Support stays inside the same portal, including on the two management dashboards.
window.SupportUI=(()=>{
'use strict';
const {esc,icon,button,panel,pill,empty,openAction,closeAction}=PortalUI;
const page=['Info','Help & support'];
const link=current=>button('go:support',icon(page[0],18)+'<span>'+page[1]+'</span>','nav-btn',
  current==='support'?'data-module-current':'');
const opening='<div id="support-page"><div role="status" class="report-status"></div><div class="report-content"></div></div>';
const me=parent.amsPortable.who(),admin=me.role==='Administrator';
const dirty=()=>!!document.querySelector('#support-form[data-dirty]');
const saving=()=>!!document.querySelector('#support-form[aria-busy=true]');
const status=row=>row.status==='Reported'?pill('Open','amber'):row.status==='Closed'?pill('Resolved','green'):pill('In progress');
const when=value=>new Date(value).toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short'});
const control=(cmd,label,primary=false)=>'<button type="button" data-support="'+cmd+'" class="btn '+(primary?'primary':'secondary')+'">'+label+'</button>';
let context;
function heading(ready){
  return '<div class="page-title report-heading"><div><h1>Help & support</h1><p>'+
    (admin?'Review requests and reply to the people who reported them.':'Report an issue and follow the Administrator’s replies here.')+
    '</p></div><div class="report-tools">'+control('refresh',icon('RefreshCw',16)+'Refresh')+
    (ready?control('create',icon('Plus',17)+'Report a problem',true):'')+'</div></div>';
}
function list(data){
  const {total,offset,limit,cases}=data;
  const source=admin?'<label>Data <select id="support-source"><option value="sample">My sample</option><option value="example" '+
    (context.dataset==='example'?'selected':'')+'>Worked example</option></select></label>':'';
  const search='<form id="support-search" class="report-controls">'+source+
    '<label>Search requests<input type="search" maxlength="120" name="query" value="'+esc(context.query)+'" placeholder="Number or subject"></label>'+
    '<div class="report-tools"><button class="btn secondary">Search</button>'+(context.query?control('clear','Clear'):'')+'</div></form>';
  const items=cases.map(row=>'<article class="report-message"><div><div class="message-meta">'+status(row)+
    '<span>#'+row.id+(admin?' · '+esc(row.reporter):'')+'</span><time datetime="'+esc(row.created)+'">'+esc(when(row.created))+'</time></div>'+
    '<h3>'+esc(row.title)+'</h3></div>'+control(row.id,'View request '+icon('ChevronRight',15))+'</article>').join('');
  const pager=total<=limit?'':'<div class="report-controls"><span>'+(offset+1)+'–'+(offset+cases.length)+' of '+total+
    '</span><div class="report-tools">'+(offset?control('previous','Previous'):'')+(offset+limit<total?control('next','Next'):'')+'</div></div>';
  const blank=context.query?empty('Search','No matching requests','Try another search.'):
    empty('Inbox','No requests yet',admin?'New requests will appear here.':'Choose Report a problem to send your first request.');
  return heading(true)+search+panel(admin?'Support requests':'My support requests',pill(total+' total'),items||blank)+pager;
}
function detail(row){
  const labels={report:'Reported',start:'In progress',comment:'Reply',resolve:'Resolved',close:'Resolved',reopen:'Reopened'};
  const history=row.timeline.map(e=>'<li><div class="message-meta"><b>'+esc(labels[e.step]||'Update')+'</b><span>'+
    (e.actor===me.id?'You':e.actor===row.reporter?esc(row.reporter):'Support')+'</span><time datetime="'+esc(e.time)+'">'+esc(when(e.time))+
    '</time></div><p>'+esc(e.message)+'</p></li>').join('');
  return '<div class="message-meta">'+status(row)+'<span>Reported by '+esc(row.reporter)+'</span></div><h2 class="request-subject">'+
    esc(row.title)+'</h2><ol class="request-history">'+history+'</ol>';
}
function editor(client,row){
  const closed=row?.status==='Closed';
  const subject='<label>Subject<input name="title" maxlength="120" required></label>';
  const action=row&&admin&&!closed?'<label>Action<select name="action"><option value="comment">Reply</option>'+
    (row.status==='Reported'?'<option value="start">Start working on it</option>':'')+
    '<option value="resolve">Resolve request</option></select></label>':'';
  const label=!row?'Describe the problem':closed?'Why do you need more help?':'Your message';
  const submit=!row?'Send request':closed?'Reopen request':admin?'Send update':'Send reply';
  const fields='<form id="support-form">'+(!row?subject:action)+'<label>'+label+
    '<textarea name="message" rows="5" maxlength="1500" required></textarea></label>'+
    '<p>Use fictional details only. Leave out passwords and private information.</p></form>';
  openAction(row?'Request #'+row.id:'Report a problem',(row?detail(row):'')+fields,
    button('close','Cancel','btn secondary')+'<button type="submit" form="support-form" class="btn primary">'+submit+'</button>','record-page support-editor');
  const form=document.getElementById('support-form'),save=document.querySelector('[form="support-form"]');
  if(row){window.scrollTo(0,0);document.getElementById('pop-title').focus({preventScroll:true})}
  form.oninput=()=>{form.dataset.dirty='true'};
  form.onsubmit=async e=>{
    e.preventDefault();
    e.stopPropagation();
    if(saving())return;
    const values=Object.fromEntries(new FormData(form));
    const op=!row?'create':closed?'reopen':values.action||'comment';
    const payload=row?{id:row.id,version:row.version,message:values.message}:values;
    form.setAttribute('aria-busy','true');
    save.disabled=true;
    try{
      const result=await (client.pending?client.retry():client.change('desk.'+op,payload));
      if(!form.isConnected)return;
      const saved=result.cases[0];
      closeAction();
      if(!row){context.query='';context.offset=0}
      context.reload('Request #'+saved.id+(row?' updated.':' sent.'));
    }catch(err){
      if(!form.isConnected)return;
      const error=document.getElementById('error');
      error.textContent=err.message;
      if(client.pending){
        error.textContent+=' Retry to check whether this message was saved.';
        save.textContent='Retry';
        for(const field of form.elements)field.disabled=true;
      }else if(!client.version){
        error.textContent+=' Copy your message, then reopen the request to see the latest changes.';
      }
      error.scrollIntoView({block:'nearest'});
    }finally{
      form.removeAttribute('aria-busy');
      save.disabled=!client.version&&!client.pending;
    }
  };
}
function mount(dataset,state,onDatasetChange){
  const root=document.getElementById('support-page');
  const content=root.querySelector('.report-content'),message=root.querySelector('.report-status');
  if(!context||context.state!==state)context={dataset,state,offset:0,query:''};
  let client,current,busy=false;
  async function load(id,success=''){
    if(busy)return;
    busy=true;
    root.setAttribute('aria-busy','true');
    message.textContent=success;
    try{
      if(id){
        const d=await client.refresh({page:'case',id});
        if(root.isConnected)editor(client,d.cases[0]);
      }else{
        client=new AMSClient(me.id,context.dataset);
        const data=await client.refresh({page:'queue',offset:context.offset,query:context.query});
        if(!root.isConnected)return;
        current=data;
        context.offset=data.offset;
        content.innerHTML=list(data);
      }
    }catch(err){
      message.textContent=(success?success+' ':'')+err.message;
      content.innerHTML=heading(false);
    }finally{
      busy=false;
      root.removeAttribute('aria-busy');
    }
  }
  context.reload=success=>load(null,success);
  root.addEventListener('click',e=>{
    const cmd=e.target.closest('[data-support]')?.dataset.support;
    if(!cmd||busy)return;
    if(cmd==='create')return editor(client);
    if(Number(cmd))return load(Number(cmd));
    if(cmd==='clear'){context.query='';context.offset=0}
    if(cmd==='previous')context.offset-=current.limit;
    if(cmd==='next')context.offset+=current.limit;
    load();
  });
  root.addEventListener('submit',e=>{
    e.preventDefault();
    if(busy)return;
    context.query=e.target.elements.query.value.trim();
    context.offset=0;
    load();
  });
  root.addEventListener('change',e=>{
    if(e.target.id!=='support-source'||busy)return;
    context.dataset=e.target.value;
    onDatasetChange?.(context.dataset);
    context.offset=0;
    context.query='';
    load();
  });
  content.innerHTML=heading(false)+'<p>Loading requests…</p>';
  load();
}
return {page,link,opening,mount,saving,dirty,reset:()=>{context=null}};
})();
