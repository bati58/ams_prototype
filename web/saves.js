// Included inside the portal closure by tools/bundle.py. All academic writes use commit().
function pending(action,active){
 const body=actionPage.querySelector('.dialog-body');
 const submit=actionPage.querySelector('[data-act="commit"]');
 const progress=actionPage.querySelector('.pending-status');
 if(!active){
  if(!progress)return;
  for(const b of actionPage.querySelectorAll('button[data-blocked]')){b.disabled=false;delete b.dataset.blocked}
  if(submit&&submit.dataset.previous){submit.innerHTML=submit.dataset.previous;delete submit.dataset.previous}
  body.removeAttribute('aria-busy');progress.remove();return;
 }
 const label=({register:'Reserving seat',amend:'Sending amendment',submit:'Submitting mark',return:'Returning mark',publish:'Publishing result'})[action]||'Saving';
 warn('');
 body.setAttribute('aria-busy','true');
 for(const b of actionPage.querySelectorAll('button:enabled')){b.disabled=true;b.dataset.blocked='true'}
 if(submit){submit.dataset.previous=submit.innerHTML;submit.innerHTML=spinner()+label+'…'}
 actionPage.querySelector('.dialog-foot').insertAdjacentHTML('beforebegin',`<div class="pending-status" role="status">${label}… Waiting for confirmation.</div>`);
}
// A draft stays in the open page only. A recheck never resubmits it.
function draftConflict(d,fresh,unavailable=false){
 const mark=d.action==='submit'||d.action==='amend';
 const samePlan=!mark||d.subject.plan?.revision===course(keyOf(d.record))?.plan?.revision;
 const editable=fresh&&samePlan&&(d.action==='amend'?fresh.state==='Published':mark?onGoing(fresh):Model.reviewable(fresh));
 const message=unavailable?'Could not load the saved record. Check your connection and try again.':
   editable?'Review the latest record before using your draft.':
   'This record cannot be edited in its current state. You can copy your draft or check again later.';
 const saved=fresh?context(fresh):subject(course(keyOf(d.record))||d.subject,d.record);
 const draft=d.scores?d.scores.map((x,i)=>d.subject.plan.components[i].name+' · '+x).join(' / ')+(d.reason?' · '+d.reason:''):mark?d.rawMark+' / 100':d.draft;
 actionState=d;
 recordPage(unavailable?'Latest record unavailable':'Record changed',
   saved+`<section class="reason-preview conflict-draft"><small>Unsent ${mark?'mark':'return reason'} · based on v${d.version}</small><p>${esc(draft)}</p></section>`+
   note(message,'amber'),
   button('discard','Discard draft','btn secondary')+
   (editable?primary('review-draft','Review draft','PenLine'):primary('check-draft','Check latest','RefreshCw')));
}
async function checkConflict(d,error){
 const draft=['submit','amend','return'].includes(d.action);
 try{snapshot=await api.refresh()}
 catch{
  if(draft)return draftConflict(d,null,true);
  refreshView(true);return;
 }
 readState=null;receipt=null;render();
 if(d.series!==snapshot.series){
  actionState=null;
  showPage('Sample reset',note('The previous sample was replaced. Its open form was cleared. No change was applied to the new sample.','amber'),primary('close','Back to records'));
  return;
 }
 if(draft)return draftConflict(d,rowById(d.id));
 refused(error,d);
}
async function checkDraft(){
 if(!actionState||working)return;
 working=true;
 try{await checkConflict(actionState)}
 finally{working=false}
}
function refused(e,d){
 const status=e.status;
 if(status===409){
  const fresh=d.id&&rowById(d.id);
  const canOpen=fresh&&fresh.state==='Submitted'&&role()==='Registrar';
  const reload=canOpen?primary('reload-review:'+d.id,'Reload version '+fresh.version,'RefreshCw'):primary('refresh','Refresh records','RefreshCw');
  const seat=d.action==='register';
  const duplicate=seat&&current().some(r=>r.code===d.code);
  const details=seat?'No new place was reserved.':canOpen?'Review the current mark before deciding again.':'Check the latest record before continuing.';
  const old=d.version;
  const compare=fresh&&fresh.version!==old?`<div class="revision-change"><span>Open copy<b>v${old}</b></span>${icon('ArrowRight',21)}<span>Current copy<b>v${fresh.version}</b></span></div>`:'';
  showPage(d.action==='publish'?'Publication blocked':seat?'Registration blocked':'Record changed',
   note(e.message,'amber')+compare+`<p class="test-case">${details} No event was added.</p>`,
   seat?(duplicate?primary('go:registrations','View registrations'):primary('go:courses:Eligible','Find eligible courses')):reload);
  actionState=null;return;
 }
 if(status===403){
  showPage('Action unavailable',note('This identity cannot make that change. Check the role and the assigned class. No record changed.','amber'),primary('refresh','Back to records'));
  actionState=null;return;
 }
 if(status===400){
  if(d.scores){scoreEditor(d);return warn(e.message)}
  if(d.action==='submit'){markForm();return fieldError($('#mark'),e.message)}
  if(d.action==='return'){returnForm();return fieldError($('#reason'),e.message)}
  return warn(e.message);
 }
 const report=$('#error');
 const message=e.kind==='read'||e.kind==='write'||e.kind==='damaged'?e.message:'Confirmation unavailable. Retry the same save or refresh before editing.';
 report.innerHTML=`<div class="save-problem">${icon('CircleAlert',19)}<div><b>Save unsuccessful</b><p>${esc(message)}</p><small>Your entry is still here.</small></div></div>`;
 const submit=actionPage.querySelector('[data-act="commit"]');
 if(!submit)return;
 submit.innerHTML=icon('RefreshCw',16)+'Retry save';
 submit.setAttribute('aria-describedby','error');
 report.scrollIntoView({block:'nearest'});submit.focus({preventScroll:true});
}
async function commit(){
 if(working||!actionState||discarding)return;
 const d=actionState;
 working=true;pending(d.action,true);
 let next;
 try{
   const data={id:d.id,code:d.code,offering:d.offering,version:d.version,series:d.series,mark:d.mark,reason:d.reason,scale:d.scale,scores:d.scores,revision:d.revision};
   if(api.pending){
    const prior=JSON.parse(api.pending);
    if(prior.action!==d.action||JSON.stringify(prior.data)!==JSON.stringify(data))
     throw states.issue(409,'Reload first to check the previous save.');
    next=await api.retry();
   }else next=await api.change(d.action,data);
   announce();
 }catch(e){
  if(d!==actionState)return;
  pending(d.action,false);
  if(e.status===409)await checkConflict(d,e);
  else refused(e,d);
  return;
 }finally{working=false}
 if(!next)return;
 snapshot=next;readState=null;
 const code=d.code||d.record.code;
 const msg={amend:code+' amendment sent for department review.',register:code+' registered. Your seat is confirmed.',submit:code+' submitted for review.',return:code+' returned to the instructor.',publish:code+' published for '+d.record?.student+'.'};
 const [action,label]=({amend:['go:submitted','View submitted'],register:['go:registrations','View registrations'],submit:['go:submitted','View submitted'],return:['go:returned','View returned'],publish:['go:events','View history']})[d.action];
 const reserved=d.action==='register'&&next.offerings.find(c=>keyOf(c)===d.offering)?.pending;
 if(reserved){
   msg.register=code+' requested. Your seat is reserved pending approval.';
 }
 const detail=d.record?people[d.record.student].name+' · '+d.record.student+' · v'+(d.version+1):course(d.offering||code).title+' · '+people[actor].name;
 receipt={action:reserved?'go:adddrop':action,label:reserved?'My requests':label,text:(parent.amsPortable.sessionOnly?'This tab only · ':'')+msg[d.action],detail};
 listOffset=0;
 if(page==='tasks')filter='';
 closePage();render();drawHistory();window.scrollTo(0,0);$('#main').focus({preventScroll:true});
}
async function exportDamaged(){
 try{
  const raw=await parent.amsPortable.recovery(dataset(),'export');
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([raw],{type:'text/plain;charset=utf-8'}));
  a.download='AMS-'+dataset()+'-damaged.txt';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 }catch(e){flash(e.message,'blue')}
}
async function resetSample(){
 if(working||people[actor].role!=='Registrar')return;
 working=true;
 try{
   if(offline&&readState?.kind==='damaged'){
    await parent.amsPortable.recovery(dataset(),'reset');
    announce(true);reloadDataset();flash('Sample restored to its initial state.');return;
   }
   if(!api?.version||api.version!==snapshot?.version)return warn('Refresh and review this sample before resetting it.');
   await api.change('reset',{});announce(true);
  reloadDataset();flash('Dataset reset.');
 }catch(e){
   if(e.status===409){
    refreshView(true);flash('The sample changed. Review the latest records before resetting.','blue');
   }else warn(e.kind?e.message:'Reset not confirmed. Refresh records before trying again.');
 }
 finally{working=false}
}
