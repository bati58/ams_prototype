// Authenticated My sample. Calculations here are previews. The server recalculates each submission.
const repeatOptions=[['all','All attempts'],['latest','Latest attempt'],['best','Best grade points']];
const repeatLabel=p=>repeatOptions.find(([k])=>k===p.repeats)[1];
const gpaNumber=n=>n==null?'—':n.toFixed(2);
const partInfo=parts=>regInfo(parts.map(x=>[x.name+' · '+x.weight+'%',x.score+' / '+x.maximum]));
const scaleInfo=p=>'<div class="grade-grid">'+p.bands.map(([min,label,points])=>
  '<div><b>'+esc(label)+'</b><span>From '+min+'%</span><small>'+points+' pts</small></div>').join('')+'</div>';
function gradingPage(v){
  const [current,...older]=v.assessment.policies;
  const header=regHead('Grading policy','Scale v'+current.version+' · '+regDate(current.created)+' · '+current.actor,
    button('grade-edit','New version','btn primary'));
  const body=p=>regInfo([['Repeated courses in cumulative GPA',repeatLabel(p)],['Rounding','Nearest hundredth · half up']])+scaleInfo(p);
  return header+panel('Current scale',pill('v'+current.version,'blue'),body(current),'reg-panel')+
    note('These are sample rules. A new version applies to future submissions. Published grades keep their original scale. Changing the repeat rule recalculates cumulative GPA.')+
    (older.length?panel('Previous versions','',older.map(p=>'<details class="reg-event"><summary>Scale v'+p.version+
      '<small>'+esc(p.actor+' · '+regDate(p.created))+'</small></summary>'+body(p)+'</details>').join(''),'reg-panel grade-archive'):'');
}
function assessmentPage(v){
  const cards=v.offerings.map(c=>{
    const spec=c.plan;
    const desc=spec.components.map(x=>x.name+' · '+x.maximum+' marks · '+x.weight+'%').join('  /  ');
    return regLine(classLabel(c)+' · '+c.title,desc,
      (spec.locked?'':button('components:'+keyOf(c),'Edit components','btn tint'))+
      button('go:roster:'+keyOf(c),'Class list','btn secondary'),
      spec.locked?pill('Locked','gray'):pill(spec.revision?'Configured':'Single mark','blue'));
  }).join('');
  const published=v.rows.filter(r=>r.state==='Published').map(r=>regLine(
    people[r.student].name+' · '+r.code,r.student+' · '+r.mark+' / 100 · '+r.released.grade,
    button('record:'+r.id,'History','btn secondary')+button('amend:'+r.id,'Request amendment','btn tint'))).join('');
  return regHead('Assessments',v.currentTerm.name+' · Set scores and weights before submitting the first mark.',primary('go:marks','Mark entry'))+
    panel('Assessment components','',cards||empty('BookOpen','No assigned classes','The Registrar assigns instructors to published offerings.'),'reg-panel')+
    panel('Published results','',published||'<p class="reg-intro">Released marks will appear here for review or amendment.</p>','reg-panel')+
    panel('Grading scale',pill('v'+v.assessment.policy.version,'blue'),scaleInfo(v.assessment.policy),'reg-panel');
}
function gpaSummary(summary){
  if(!summary?.semesters.length)return '<p class="reg-intro">GPA will appear after the first result is released.</p>';
  const total=summary.cumulative;
  return '<div class="gpa-stats">'+[['Cumulative GPA',gpaNumber(total.gpa)],['Credits counted',total.credits],['Quality points',total.quality]].map(
    ([label,value])=>'<div><small>'+label+'</small><strong>'+value+'</strong></div>').join('')+'</div>'+
    summary.semesters.map(t=>regLine(t.name+' · '+t.id,t.credits+' credits · '+t.quality+' quality points · Cumulative '+gpaNumber(t.cumulative.gpa),
      pill('Term GPA '+gpaNumber(t.gpa),'blue'),'','GraduationCap')).join('');
}
function gpaPage(v){
  const s=v.assessment;
  return regHead('My GPA','Released results across terms · '+repeatLabel(s.policy)+' for repeated courses',link('go:transcript','My transcript')+link('go:results','My results'))+
    panel('Academic progress','',gpaSummary(s.gpa),'reg-panel')+
    panel('Published courses','',resultsFor(v.registry,actor),'reg-panel')+
    note('Term GPA includes every released course in that term, including failures. Cumulative GPA uses the repeat rule above. Each course contributes its credits multiplied by its grade points.');
}
function componentEditor(parts,scale){
  return parts.map((part,index)=>{
    const [name,max,weight]=scale?[part[1],part[0],part[2]]:[part.name,part.maximum,part.weight];
    return '<div class="assessment-row">'+
      regInput('label',scale?'Grade':'Component',name,'required maxlength="'+(scale?10:60)+'"')+
      regInput('limit',scale?'Minimum %':'Max. score',max,'required step="0.01" min="'+(scale?'0" max="100':'0.01" max="9999')+'"','number')+
      regInput('value',scale?'Points':'Weight %',weight,'required step="0.01" min="'+(scale?'0" max="10':'0.01" max="100')+'"','number')+
      button('remove-part:'+index,icon('X',16),'iconbtn','aria-label="Remove row '+(index+1)+'"')+'</div>';
  }).join('');
}
function assessmentSetup(id){
  const scale=!id,p=view().assessment.policy,c=id&&course(id);
  if(scale?role()!=='Registrar':role()!=='Instructor'||!c?.plan||c.plan.locked)return;
  const op=scale?'grading':'components';
  const list=scale?p.bands:c.plan.components;
  const fields=(scale?regSelect('repeats','Repeated courses',repeatOptions,p.repeats):
    '<div class="reg-wide">'+subject(c)+'</div>')+
    '<div class="reg-wide"><div id="component-list">'+componentEditor(list,scale)+'</div>'+
    '<div class="reg-controls assessment-tools">'+button('add-part',icon('Plus',15)+(scale?'Add band':'Add component'),'btn secondary')+
    (scale?'':button('sample-parts','Use coursework and exam','btn tint')+'<strong id="weight-sum" aria-live="polite"></strong>')+'</div></div>';
  regForm(scale?'New grading policy':'Assessment components',op,fields,scale?'Save new version':'Save components',
    scale?{version:p.version}:{offering:id,revision:c.plan.revision},
    scale?'List grade thresholds from highest to lowest. Finish at zero. Grades already released keep their original points.':
      'Weights must add up to 100%. The first submission locks the components for this section.');
  refreshWeights();
}
function partValues(){
  return Array.from(document.querySelectorAll('.assessment-row'),line=>Array.from(line.querySelectorAll('input'),x=>x.value));
}
function refreshWeights(){
  const sum=$('#weight-sum');
  if(sum)sum.textContent=Number(partValues().reduce((n,x)=>n+Number(x[2]),0).toFixed(2))+'% allocated';
}
function editRows(op,index){
  const scale=actionState.op==='grading';
  const parts=partValues().map(([name,limit,value])=>scale?[limit,name,value]:{name,maximum:limit,weight:value});
  if(op==='remove-part'){
    if(parts.length<=(scale?2:1))return warn('Keep at least '+(scale?'two bands.':'one component.'));
    parts.splice(Number(index),1);
  }else if(op==='sample-parts'){
    parts.splice(0,parts.length,{name:'Coursework',maximum:40,weight:40},{name:'Final exam',maximum:100,weight:60});
  }else{
    if(parts.length>=(scale?20:12))return warn('The maximum number of rows has been reached.');
    parts.push(scale?['','','']:{name:'',maximum:100,weight:''});
  }
  warn('');
  actionState.dirty=true;
  $('#component-list').innerHTML=componentEditor(parts,scale);
  refreshWeights();
  if(op==='add-part')$('#component-list .assessment-row:last-child input').focus();
}

function submissionHistory(r){
  if(!r.submissions?.length)return '';
  return sectionTitle('History','Assessment history')+r.submissions.map((s,i)=>{
    const status=s.decisions.at(-1),released=status?.stage==='Registrar'&&status.decision==='Approved';
    const outcome=released?'Released':status?.decision==='Returned'?'Returned':status?'Department approved':'Submitted';
    return '<details class="reg-event submission-history" '+(i?'':'open')+'><summary><b>v'+s.version+' · '+s.total+' / 100 · '+esc(s.grade)+'</b>'+
      pill(outcome,released?'green':'blue')+'</summary>'+partInfo(s.parts)+
      '<p>'+esc((s.legacy?'Imported · ':'')+'Scale v'+s.scale+' · '+s.points+' points · '+(s.actor||'Unknown')+
      (s.submitted?' · '+regDate(s.submitted):''))+'</p>'+
      (s.amendment?note('Amendment requested · '+s.amendment,'amber'):'')+
      s.decisions.map(x=>'<p><b>'+esc(x.stage+' · '+x.decision)+'</b> · '+esc(x.actor+' · '+regDate(x.decided)+' · '+x.note)+'</p>').join('')+'</details>';
  }).join('');
}
function scoreEditor(d){
  const r=d.record,c=d.subject,amend=!!r.released;
  const initial=d.scores||r.submissions[0]?.parts.map(x=>x.score)||[];
  const values=c.plan.components.map((x,i)=>regInput('score',esc(x.name+' · '+x.weight+'% · out of '+x.maximum),initial[i]??'',
    'required min="0" step="0.01" max="'+x.maximum+'"','number')).join('');
  const feedback=r.state==='Returned'?note('Review feedback · '+r.reason,'amber'):'';
  recordPage(amend?'Request amendment':r.state==='Returned'?'Correct scores':'Enter scores',
    markSteps(false)+subject(c,r)+feedback+(amend?note('Published result · '+r.released.total+' / 100 · '+r.released.grade+
      '. This stays visible until the amendment is approved and released.','amber'):'')+
    '<form id="score-form">'+values+(amend?'<label class="reg-wide">Reason for amendment<textarea id="amendment" required rows="3" maxlength="300">'+
      esc(d.reason??r.submissions[0]?.amendment??'')+'</textarea></label>':'')+
    '<div class="reg-wide" id="score-total" aria-live="polite"></div></form>',
    cancel()+'<button class="btn primary" form="score-form" type="submit">Review scores '+icon('ArrowRight',16)+'</button>');
  previewScores(false);
}
function previewScores(save){
  const d=actionState,r=d.record,scale=r.originalPolicy||view().assessment.policy;
  const scores=Array.from(document.querySelectorAll('#score-form [name=score]'),x=>x.value);
  const out=$('#score-total');
  if(!scores.every(x=>/^\d{1,4}(\.\d{1,2})?$/.test(x))){
    out.innerHTML=note('Enter all scores with up to two decimal places. A zero counts as a score.');
    return;
  }
  // Match the server’s half-up calculation, including exact grade boundaries.
  const units=x=>BigInt(Math.round(Number(x)*100));
  let n=0n,den=1n;
  const parts=d.subject.plan.components.map((part,i)=>{
    const maximum=units(part.maximum);
    n=n*maximum+units(scores[i])*units(part.weight)*den;
    den*=maximum;
    return {...part,score:scores[i]};
  });
  if(parts.some(x=>Number(x.score)>x.maximum)){
    out.innerHTML=note('A score exceeds its maximum.','amber');
    return;
  }
  const total=Number((2n*n+den)/(2n*den))/100;
  const [,letter,points]=scale.bands.find(([min])=>total>=min);
  const outcome=note('Weighted total · '+total+' / 100 · '+letter+' · '+points+' points · Scale v'+scale.version);
  out.innerHTML=outcome;
  if(!save)return;
  d.scores=scores;
  d.scale=scale.version;
  d.revision=d.subject.plan.revision;
  d.reason=$('#amendment')?.value.trim();
  if(r.released&&!d.reason)return warn('Explain why the published mark needs an amendment.');
  d.dirty=true;
  recordPage('Review scores',markSteps(true)+subject(d.subject,r)+partInfo(parts)+outcome+
    (r.released?note('Current result · '+r.released.total+' / 100 · '+d.reason,'amber'):'')+
    note('The department head reviews this version before the Registrar can release it.'),
    button('edit','Edit scores','btn secondary')+primary('commit',r.released?'Send amendment':'Submit scores','Send'));
}
