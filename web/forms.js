// Included inside the portal closure by tools/bundle.py. Drafts stay in this tab.
function startMark(id,rawMark,amend=false,prior=null){
 const r=rowById(id);
 if(!r||role()!=='Instructor')return;
 if(amend?!r.released||r.state!=='Published':!onGoing(r))return recordDialog(id);
 actionState={id,action:amend?'amend':'submit',version:r.version,series:snapshot.series,record:r,subject:course(keyOf(r)),rawMark,
   scale:view().assessment?.policy.version};
 if(prior?.scores)Object.assign(actionState,{scores:prior.scores,reason:prior.reason,dirty:true});
 markForm();
}
function markSteps(review){
 return `<ol class="mark-steps" aria-label="Mark submission"><li ${review?'':'aria-current="step"'}>${icon(review?'CircleCheck':'PenLine',16)}1 · Enter mark</li><li ${review?'aria-current="step"':''}>${icon('Send',16)}2 · Review and send</li></ol>`;
}
function markForm(){
 const d=actionState,r=d.record;
 if(d.subject.plan?.revision||r.released)return scoreEditor(d);
 d.action='submit';
 recordPage(r.state==='Returned'?'Correct mark':'Enter mark',markSteps(false)+context(r)+(view().assessment&&!d.subject.plan.locked?note('This class uses a single mark. Configure weighted components in Assessments before the first submission.')+link('go:assessments','Assessments'):'')+`<form id="mark-form" novalidate>
 <label for="mark">${r.state==='Returned'?'Revised mark':'Mark'} out of 100</label>
 <div class="numeric-box"><input id="mark" type="text" inputmode="numeric" autocomplete="off" aria-required="true" aria-describedby="hint error" placeholder="0–100" value="${esc(d.rawMark??d.mark??'')}"><span aria-hidden="true">/ 100</span></div>
 <div class="seat-track mark-track" aria-hidden="true"><span style="width:${d.mark??0}%"></span></div>
 <small id="hint" aria-live="polite">Whole numbers only. Zero is a valid mark.</small></form>`,
 cancel()+'<button class="btn primary" form="mark-form" type="submit">Review mark '+icon('ArrowRight',16)+'</button>');
 if(d.rawMark!==undefined)validateDraft($('#mark'));
}
function confirmMark(){
 const d=actionState;
 d.rawMark=$('#mark').value;
 try{d.mark=Model.validateMark(d.rawMark)}
 catch(e){fieldError($('#mark'),e.message);return}
 const previous=d.record.mark;
 const summary=`<div class="mark-comparison">${previous===null?'':`<div><small>Previous mark</small><b>${previous} / 100</b></div>${icon('ArrowRight',20)}`}<div><small>${previous===null?'Mark to submit':'Revised mark'}</small><b>${d.mark} / 100</b></div></div>`;
 recordPage('Review mark',markSteps(true)+context(d.record,true)+summary+note(view().assessment?'Grade · '+view().assessment.policy.bands.find(([min])=>d.mark>=min)[1]+' · Scale v'+d.scale+'. Send to the department head for review.':'Send this mark to the Registrar. Further changes require a return.'),
 button('edit','Edit mark','btn secondary')+primary('commit',d.record.state==='Returned'?'Resubmit mark':'Submit mark','Send'));
}
function review(id,draft){
 const r=rowById(id);
 if(!r||role()!=='Registrar')return;
 if(!Model.reviewable(r))return recordDialog(id);
 const log=view().events.filter(e=>e.id===id);
 actionState={id,version:r.version,series:snapshot.series,record:r,subject:course(keyOf(r)),log,draft};
 if(draft)returnForm();else reviewForm();
}
function reviewForm(){
 const d=actionState,r=d.record;
 const lastReturn=d.log.find(e=>e.state==='Returned');
 const trace=`<details class="trace"><summary>${icon('History',16)}Record history · ${d.log.length} events ${icon('ChevronDown',16)}</summary>${history(d.log)}</details>`;
 const waiting=r.submissions&&!r.departmentApproved;
 const guidance=r.offlineApproval?'Department approved v'+r.version+' · '+r.offlineApproval.actor+' · '+r.offlineApproval.note:waiting?'Waiting for department approval of v'+r.version+'. You can return this version for correction.':
   r.submissions?'The department approved v'+r.version+'. Check the scores before final approval and publication.':'Check the mark and version. Publication locks this record.';
 recordPage('Review submission',context(r)+submissionHistory(r)+(lastReturn?'<div class="last-return">'+note('Previous return · v'+lastReturn.version+' — '+lastReturn.reason,'amber')+'</div>':'')+note(guidance,waiting?'amber':'blue')+trace,
 button('return',icon('Undo2',16)+'Return for correction','btn secondary')+(waiting?'':primary('publish',r.submissions?'Approve and publish':'Publish','Check')));
}
function returnForm(){
 const d=actionState;d.action='return';
 const draft=d.draft||'';
 recordPage('Return for correction',context(d.record)+`<form id="return-form"><label for="reason">Reason for return</label>
 <textarea rows="4" id="reason" aria-required="true" aria-describedby="reason-hint error" placeholder="Tell the instructor what to check.">${esc(draft)}</textarea>
 <small id="reason-hint" aria-live="polite">Required · ${draft.length} / ${Model.reasonLimit} characters</small></form>`+
 note(d.record.released?'The current published mark stays visible to the student.':'This feedback is for staff. The submission remains hidden from the student.'),
 button('back-review','Back','btn secondary')+'<button class="btn primary" form="return-form" type="submit">Review return</button>');
}
function publishForm(){
 const d=actionState;
 if(d.record.submissions&&!d.record.departmentApproved)return reviewForm();
 d.action='publish';
 recordPage('Publish this mark?',context(d.record,true)+`<div class="outcome-box blue">${icon('GraduationCap',25)}<div><small>Result for ${d.record.student}</small><b>${d.record.mark} / 100</b></div></div>`+
 note('The result becomes visible to '+people[d.record.student].name+' and cannot be edited directly.','amber'),
 button('back-review','Back','btn secondary')+primary('commit','Confirm publication','BadgeCheck'));
}

function checkReturn(){
 const field=$('#reason');
 actionState.draft=field.value;
 try{actionState.reason=states.reason(field.value)}
 catch(e){fieldError(field,e.message);return}
 confirmReturn();
}
function confirmReturn(){
 const d=actionState,r=d.record;
 recordPage('Confirm return',context(r)+`<section class="reason-preview"><small>Feedback for ${esc(people[course(keyOf(r)).instructor]?.name||'the assigned instructor')}</small>
   <p>${esc(d.reason)}</p></section>`+
   note(r.released?'The instructor can revise the amendment. The original mark remains visible.':'The instructor will be able to correct this mark. The student will still see “Awaiting publication”.'),
   button('return','Edit reason','btn secondary')+primary('commit','Confirm return','Undo2'));
}
