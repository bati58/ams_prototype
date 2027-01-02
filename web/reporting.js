// Academic reports and the local inbox share the signed-in portal's normal page body.
window.ReportUI=(()=>{
'use strict';
const {esc,icon,pill,empty,panel}=PortalUI;
const titles={transcript:'My transcript',reports:'Reports',inbox:'Inbox'};
const supports=page=>Object.hasOwn(titles,page);
const heading=(page,sub,actions='')=>'<div class="page-title report-heading"><div><h1>'+titles[page]+'</h1><p>'+esc(sub)+'</p></div><div class="report-tools">'+actions+'</div></div>';
const opening=page=>'<div id="report-page"><div class="report-content">'+heading(page,'Loading records…')+'</div><div role="status" class="report-status"></div></div>';
const action=(id,label,primary=false,attrs='')=>'<button type="button" class="btn '+(primary?'primary':'secondary')+'" data-report="'+id+'" '+attrs+'>'+label+'</button>';
const refresh=()=>action('refresh',icon('RefreshCw',16)+'Refresh');
const pdf=()=>parent.amsPortable.offline
  ?action('print',icon('FileText',17)+'Print / Save PDF',true)
  :action('pdf',icon('FileText',17)+'Download PDF',true);
const number=n=>n==null?'—':Number(n).toFixed(2);
const when=time=>new Date(time).toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short'});
const summary=items=>'<div class="report-stats">'+items.map(([label,value,note])=>'<div class="panel"><span>'+esc(label)+'</span><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small></div>').join('')+'</div>';
const course=r=>'<b>'+esc(r.code)+'</b> · '+esc(r.section)+'<small>'+esc(r.title)+'</small>';
function grid(labels,lines,total){
  const row=values=>'<tr>'+values.map((v,i)=>i?'<td>'+(v===''?'':'<span class="report-label" aria-hidden="true">'+esc(labels[i])+'</span>'+v)+'</td>':'<th scope="row">'+v+'</th>').join('')+'</tr>';
  return '<div class="report-scroll" tabindex="0" role="region" aria-label="Course table"><table class="'+(total?'section-report':'grade-report')+'"><thead><tr>'+
    labels.map(l=>'<th scope="col">'+esc(l)+'</th>').join('')+'</tr></thead><tbody>'+lines.map(row).join('')+
    '</tbody>'+(total?'<tfoot>'+row(total)+'</tfoot>':'')+'</table></div>';
}
function transcript(d){
  const g=d.gpa.cumulative;
  const rule={all:'All attempts',best:'Best attempt',latest:'Latest attempt'}[d.repeats];
  let html=heading('transcript',[d.name,d.student,d.programme].filter(Boolean).join(' · '),pdf());
  if(!d.items.length)return html+panel('Released results','',empty('GraduationCap','No released results yet','Your courses and grades will appear here after publication.'));
  html+=summary([['Cumulative GPA',number(g.gpa),rule],['Credits',g.credits,'Included in GPA'],['Quality points',number(g.quality),'Across all terms'],['Results',d.items.length,'Published attempts']]);
  html+='<p class="report-help">Unofficial sample · Only released grades appear. An asterisk marks an attempt excluded from cumulative GPA.</p>';
  for(const term of d.gpa.semesters){
    const rows=d.items.filter(r=>r.termId===term.id).map(r=>[course(r)+(r.included?'':' *'),r.credits,r.mark,esc(r.grade),number(r.points)]);
    html+=panel(esc(term.name),pill('Term GPA · '+number(term.gpa),'teal'),grid(['Course · Section','Credits','Mark','Grade','Points'],rows));
  }
  return html;
}
function reports(d){
  const t=d.totals,performance=d.kind==='performance';
  const tab=(id,label)=>action(id,label,false,'aria-pressed="'+(id===d.kind)+'"');
  const choices=d.terms.map(term=>'<option value="'+esc(term.id)+'" '+(term.id===d.term.id?'selected':'')+'>'+esc(term.name)+(term.active?' · Current':'')+'</option>').join('');
  const toolbar='<div class="report-controls"><div class="report-tools" role="group" aria-label="Report type">'+tab('enrolment','Enrolment')+tab('performance','Performance')+
    '</div><label>Term <select id="report-term">'+choices+'</select></label></div>';
  const stats=performance?[['Released',t.released,t.pending+' awaiting release'],['Pass rate',t.rate==null?'—':t.rate+'%',t.passed+' passed'],['Failed',t.failed,'Zero grade points'],['Mean mark',number(t.average),'Out of 100']]:
    [['Enrolled',t.enrolled,'Active registrations'],['Reserved',t.reserved,'Awaiting approval'],['Available',t.available,'Open seats'],['Capacity',t.capacity,d.items.length+' published sections']];
  const description=performance?'Pass rate and mean mark include all released results, including failures. A pass earns grade points.':'Totals count registrations across sections. Pending requests hold seats until a decision or cancellation.';
  const values=r=>d.columns.map(([key])=>r[key]==null?'—':key==='average'?number(r[key]):key==='rate'?r[key]+'%':r[key]);
  return heading('reports',d.scope+' · '+d.date,action('csv','Export CSV')+pdf())+toolbar+summary(stats)+
    panel(performance?'Released results by section':'Enrolment by section',pill(d.term.name),
      '<p class="report-help">'+description+'</p>'+(d.items.length?
      grid(['Course · Section','Dept',...d.columns.map(c=>c[0]==='rate'?'Pass rate':c[1])],d.items.map(r=>[course(r),esc(r.department),...values(r)]),['Total','',...values(t)]):
      empty('BookOpen','No published sections','There are no sections in your reporting scope for this term.')));
}
function inbox(d,example){
  const help=example?PortalUI.button('mode:term','Back to My sample','btn secondary'):
    PortalUI.button('go:support','Help & support','btn secondary');
  const controls=refresh()+(d.unread?action('readAll','Mark all as read',true):'');
  const messages=d.items.map(n=>{
    const tools=(n.category==='Support'?help:'')+(n.opened?'':action('read-'+n.id,'Mark as read'));
    const tone=n.category==='Deadline'?'amber':n.category==='Release'?'teal':'blue';
    return '<article class="report-message '+(n.opened?'':'is-new')+'"><div><div class="message-meta">'+pill(n.category,tone)+
      '<time datetime="'+esc(n.created)+'">'+esc(when(n.created))+'</time>'+(n.opened?'':'<b>Unread</b>')+
      '</div><h3>'+esc(n.title)+'</h3><p>'+esc(n.body)+'</p></div>'+
      (tools?'<div class="report-tools">'+tools+'</div>':'')+'</article>';
  }).join('');
  const pager=d.total<=d.limit?'':'<div class="report-controls"><span>'+ (d.offset+1)+'–'+(d.offset+d.items.length)+' of '+d.total+'</span><div class="report-tools">'+
    action('previous','Previous',false,d.offset?'':'disabled')+action('next','Next',false,d.offset+d.limit<d.total?'':'disabled')+'</div></div>';
  return heading('inbox',d.unread+' unread · '+d.total+' total',controls)+
    panel('Notifications','',messages||empty('Inbox','You’re up to date','New updates and support replies will appear here.'))+pager+
    (parent.amsPortable.offline?'<p class="report-help">Notifications from My sample are stored in this browser.</p>':
    example?'<p class="report-help">These notifications belong to My sample.</p>':'');
}
// The preview and the full Inbox use the same recipient-scoped data and read operations.
const bell=()=>document.getElementById('notification-toggle');
function badge(count){
  const toggle=bell();
  if(!toggle)return;
  toggle.querySelector('.notification-count')?.remove();
  if(count)toggle.insertAdjacentHTML('beforeend','<span class="notification-count" aria-hidden="true">'+(count>99?'99+':count)+'</span>');
  const label='Notifications'+(count?', '+count+' unread':'');
  toggle.setAttribute('aria-label',label);
  toggle.title=label;
}
async function personal(body){
  const res=await parent.amsPortable.api('/inbox',{method:'POST',body:JSON.stringify({...body,personal:true})});
  const data=await res.json();
  if(!res.ok)throw Error(data.error||'Could not load notifications.');
  return data;
}
function mountBell(page,state){
  const toggle=bell(),menu=document.getElementById('notifications');
  let latest=0;
  const update=count=>{state.unread=count;badge(count)};
  if(state.unread!=null)badge(state.unread);
  else if(page!=='inbox'){
    personal({action:'count'}).then(data=>{
      if(toggle.isConnected&&!latest&&state.unread==null)update(data.unread);
    }).catch(()=>{ /* Opening the bell retries and exposes any error. */ });
  }
  const close=()=>{
    if(menu.hidden)return;
    ++latest;
    toggle.setAttribute('aria-expanded','false');
    menu.hidden=true;
    menu.replaceChildren();
  };
  async function preview(action='view',key,through){
    const token=++latest;
    menu.setAttribute('aria-busy','true');
    const list=menu.querySelector('.notification-list');
    try{
      const data=await personal({action,id:key,through,limit:5});
      if(!toggle.isConnected)return;
      if(action!=='view')document.getElementById('report-page')?.dispatchEvent(new Event('notice-read'));
      if(token!==latest){
        if(menu.hidden&&action!=='view')update(data.unread);
        return;
      }
      update(data.unread);
      const mark=data.unread?'<button type="button" class="text-link" data-notice="all">Mark all as read</button>':'';
      menu.querySelector('.notification-top').innerHTML='<h2>Notifications'+(state.dataset==='example'?' · My sample':'')+'</h2>'+mark;
      list.innerHTML=data.items.map((n,i)=>'<article class="'+(n.opened?'':'is-new')+'"><strong>'+esc(n.title)+'</strong>'+
        '<p>'+esc(n.body)+'</p><div><time datetime="'+esc(n.created)+'">'+esc(when(n.created))+'</time>'+
        (n.opened?'':'<button type="button" class="text-link" data-notice="'+i+'" aria-label="Mark as read · '+esc(n.title)+'">Mark as read</button>')+
        '</div></article>').join('')||'<p>You’re all caught up.</p>';
      menu.querySelector('.notification-note').textContent='';
      menu.onclick=e=>{
        const item=e.target.closest('[data-notice]');
        if(!item||menu.getAttribute('aria-busy')==='true')return;
        const i=item.dataset.notice;
        if(i==='all')preview('readAll',undefined,data.newest);
        else preview('read',data.items[i].id);
      };
      if(action!=='view')menu.querySelector('[data-notice],.notification-all').focus({preventScroll:true});
    }catch(err){
      if(token!==latest)return;
      if(action==='view')list.replaceChildren();
      menu.querySelector('.notification-note').textContent=err.message+' Close and reopen to retry.';
    }finally{
      if(token===latest)menu.removeAttribute('aria-busy');
    }
  }
  toggle.onclick=()=>{
    if(!menu.hidden)return close();
    menu.hidden=false;
    toggle.setAttribute('aria-expanded','true');
    menu.innerHTML='<div class="notification-top"><h2>Notifications</h2></div>'+
      '<div class="notification-list"><p>Loading notifications…</p></div><div class="notification-note" role="status"></div>'+
      PortalUI.button('go:inbox','View all notifications'+icon('ArrowRight',15),'notification-all text-link');
    preview();
  };
  toggle.parentElement.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&!menu.hidden){
      e.preventDefault();e.stopPropagation();close();toggle.focus();
    }
  });
  toggle.parentElement.addEventListener('focusout',e=>{
    if(e.relatedTarget&&!toggle.parentElement?.contains(e.relatedTarget))close();
  });
}
document.addEventListener('click',e=>{
  if(!e.target.closest('.notification-center')&&bell()?.getAttribute('aria-expanded')==='true')bell().click();
},true);
function mount(page,state){
  mountBell(page,state);
  const root=document.getElementById('report-page');
  if(!root||!supports(page))return;
  const content=root.querySelector('.report-content'),status=root.querySelector('.report-status');
  const mailbox=page==='inbox';
  let current,busy=false;
  async function request(cmd='refresh',term=current?.term?.id){
    if(busy)return;
    const [op,key]=cmd.split('-');
    const download=['csv','pdf'].includes(op);
    const kind=page==='transcript'?'transcript':['performance','enrolment'].includes(op)?op:current?.kind||'enrolment';
    const step=op==='previous'?-1:op==='next'?1:0;
    const offset=!current||op==='refresh'||!mailbox?0:current.offset+step*current.limit;
    const body=mailbox?{action:op==='refresh'||step?'view':op,personal:true,id:key?(Number(key)||key):undefined,through:current?.newest,offset}:
      {kind,term,format:download?op:'view'};
    busy=true;
    root.setAttribute('aria-busy','true');
    status.textContent=download?'Preparing download…':'';
    try{
      const response=await parent.amsPortable.api(mailbox?'/inbox':'/reports',{method:'POST',body:JSON.stringify(body)});
      if(!response.ok)throw Error((await response.json()).error);
      if(download){
        const blob=await response.blob();
        if(!root.isConnected)return;
        const link=document.createElement('a');
        link.href=URL.createObjectURL(blob);
        link.download='AMS-'+kind+'-'+current.date+'.'+op;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(()=>URL.revokeObjectURL(link.href),30000);
        status.textContent='';
        return;
      }
      const data=await response.json();
      if(!root.isConnected)return;
      current=data;
      content.innerHTML=({transcript,reports,inbox})[page](data,state.dataset==='example');
      if(page==='inbox'){
        state.unread=data.unread;
        badge(data.unread);
      }
      if(step)root.scrollIntoView({block:'start'});
      if(op!=='refresh'){
        const focus=op==='term'?'#report-term':'[data-report="'+op+'"]';
        (content.querySelector(focus)||content.querySelector('[data-report="refresh"]'))?.focus({preventScroll:true});
      }
    }catch(err){
      if(!root.isConnected)return;
      if(!current)content.innerHTML=heading(page,'Records unavailable',refresh());
      else if(page==='reports')content.querySelector('select').value=current.term.id;
      status.textContent=err.message||'Could not load the records. Try again.';
      status.scrollIntoView({block:'nearest'});
    }finally{
      busy=false;
      root.removeAttribute('aria-busy');
    }
  }
  root.addEventListener('click',e=>{
    const cmd=e.target.closest('[data-report]')?.dataset.report;
    if(cmd==='print')window.print();
    else if(cmd)request(cmd);
  });
  if(page==='inbox')root.addEventListener('notice-read',()=>request());
  root.addEventListener('change',e=>{
    if(e.target.id!=='report-term')return;
    if(busy)e.target.value=current.term.id;
    else request('term',e.target.value);
  });
  request();
}
return {supports,opening,mount};
})();
