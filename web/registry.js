// Shared registry forms, including course changes in the offline sample.
const setupLabels={department:'Departments',programme:'Programmes',course:'Courses',term:'Terms & windows',section:'Sections',offering:'Offerings'};
const setupIcons={department:'Building2',programme:'GraduationCap',course:'BookOpen',term:'CalendarDays',section:'Users',offering:'ClipboardCheck'};
const profileLabels={name:'Full name',programme:'Programme',year:'Year of study',status:'Student status',phone:'Phone'};
const regButton=(op,label,style='btn secondary',id='')=>button('registry:'+op+(id?':'+id:''),label,style);
const regLine=(title,caption,actions='',tag='',art='BookOpen')=>`
  <div class="reg-line"><div class="name-block">${square(art)}<div><h3>${esc(title)}</h3><small>${esc(caption)}</small></div></div>
  <div class="reg-controls">${tag}${actions}</div></div>`;
const regHead=(title,hint,controls='')=>`<div class="page-title reg-head"><div><h1>${title}</h1><p>${esc(hint)}</p></div><div class="reg-controls">${controls}</div></div>`;
const regInfo=(list)=>'<dl class="reg-info">'+list.map(([label,value])=>pair(esc(label),esc(value||'—'))).join('')+'</dl>';
const regLookup=(data,kind,id)=>data[kind].find(x=>x.id===id);
const regDate=time=>new Date(time).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'});
function setupPage(data){
  const tab=Object.hasOwn(setupLabels,filter)?filter:'department';
  const active=data.term.find(t=>t.active);
  const tabs=Object.entries(setupLabels).map(([key,label])=>button('go:setup:'+key,label,'reg-tab','aria-pressed="'+(tab===key)+'"')).join('');
  const info={department:'Departments are also available when an Administrator assigns an account.',
    programme:'Each programme belongs to one department.',
    course:'Set the programme, credit value and required prior course.',
    term:'Create a term, then activate it when ready. Registration dates include both days in Addis Ababa.',
    section:'Give each class section a unique name within its term.',
    offering:'Assign an instructor and publish a course section. Only published offerings in the active term appear in portals.'};
  const listing=data[tab].map(item=>{
    let heading=item.name,sub=item.id,tag='',controls=regButton(tab,'Edit','btn tint',item.id);
    if(tab==='programme')sub+=' · '+regLookup(data,'department',item.department).name;
    if(tab==='course')sub+=' · '+item.programme+' · '+item.credits+' credits · '+(item.prerequisite?'Requires '+item.prerequisite:'No prerequisite');
    if(tab==='term'){
      sub+=' · '+(item.year?item.year+' · '+item.start+' to '+item.end:'Sample calendar');
      sub+=item.opens?' · Registration '+item.opens+' to '+item.closes:' · Open registration';
      tag=item.active?pill('Active','green'):regButton('activate','Activate','btn secondary',item.id);
    }
    if(tab==='section')sub+=' · '+regLookup(data,'term',item.term).name;
    if(tab==='offering'){
      const sec=regLookup(data,'section',item.section);
      const lecturer=regLookup(data,'instructors',item.instructor);
      const tutor=lecturer?.department===regLookup(data,'course',item.code).department?lecturer.name:'Needs instructor';
      heading=item.code+' · '+regLookup(data,'course',item.code).name;
      sub=regLookup(data,'term',sec.term).name+' · Section '+sec.name+' · '+tutor+' · '+item.enrolled+' / '+item.capacity+' enrolled'+(item.reserved?' · '+item.reserved+' pending':'');
      tag=item.published?pill('Published','green'):pill('Draft','amber');
      if(!item.published)controls+=regButton('publish','Publish','btn primary',item.id);
    }
    return regLine(heading,sub,controls,tag,setupIcons[tab]);
  }).join('');
  return regHead('Academic setup','Current term · '+(active?.name||'No active term'),regButton('history',icon('History',16)+'Change history'))+
    '<div class="reg-tabs" role="group" aria-label="Academic setup">'+tabs+'</div>'+
    panel(setupLabels[tab],regButton(tab,icon('Plus',17)+'Add '+tab,'btn primary'),'<p class="reg-intro">'+info[tab]+'</p>'+listing,'reg-panel');
}
function resultsFor(data,id){
  const list=data.results.filter(x=>x.student===id);
  const summary=view().assessment.gpa||view().assessment.gpas?.[id];
  return list.map(x=>regLine(x.code+' · '+x.title,x.term+' · Section '+x.section+' · '+x.credits+' credits · '+x.points+
    ' points · Scale v'+x.scale+(x.legacy?' · Imported':'')+(summary?.included.includes(x.id)?'':' · Excluded from cumulative GPA'),
    '',pill(x.mark+' / 100 · '+x.grade,'green'),'GraduationCap')).join('')||
    '<p class="reg-intro">No published results yet.</p>';
}
function studentDetails(data,s){
  const programme=regLookup(data,'programme',s.programme);
  return regInfo([['Student ID',s.id],['Academic name',s.name],['Programme',programme?programme.id+' · '+programme.name:'Unassigned'],
    ['Year of study',s.year],['Status',s.status],['Phone',s.phone]]);
}
function correctionRows(data,staff){
  return data.corrections.map(x=>{
    const pending=x.status==='Pending';
    const title=(staff?x.student+' · ':'')+profileLabels[x.field];
    const desc=(x.original||'Empty')+' → '+(x.proposed||'Empty')+' · '+regDate(x.submitted);
    return regLine(title,desc,regButton('review',staff&&pending?'Review':'View','btn tint',x.id),
      pill(x.status,pending?'amber':x.status==='Approved'?'green':'gray'),'ClipboardCheck');
  }).join('')||'<p class="reg-intro">No correction requests yet.</p>';
}
function registryPage(data){
  if(page==='setup')return setupPage(data);
  if(page==='studentfile'){
    const s=data.students[0];
    return regHead('My student record','Contact the Registrar about changes to your academic details.',
      regButton('request',icon('PenLine',17)+'Request correction','btn primary'))+
      panel('Student details','',studentDetails(data,s),'reg-panel')+
      panel('Correction requests','',correctionRows(data,false),'reg-panel')+
      panel('Published results',link('go:gpa','My GPA'),resultsFor(data,s.id),'reg-panel');
  }
  if(page==='corrections')return regHead('Corrections','Review student requests. Approved changes update the academic record.',
     regButton('history','Change history'))+panel('Student requests',pill(data.corrections.filter(x=>x.status==='Pending').length+' pending','amber'),
     correctionRows(data,true),'reg-panel');
  const controls=regButton('import','Import CSV')+regButton('student',icon('Plus',16)+'Add student','btn primary');
  const list=data.students.map(s=>regLine(s.name,s.id+' · '+(s.programme||'Unassigned')+' · Year '+s.year+(s.linked?'':' · No sign-in account'),
    regButton('details','View','btn secondary',s.id)+regButton('student','Edit','btn tint',s.id),
    pill(s.status,s.status==='Active'?'green':'amber'),'UserRound')).join('');
  return regHead('Student records','Manage academic details. Administrators manage sign-in accounts.',controls)+
    panel('Students · '+data.students.length,regButton('history','Change history','text-link'),
    '<div class="reg-search"><label class="search-field">'+icon('Search',18)+'<input type="search" id="student-search" aria-label="Find a student" placeholder="Name, ID, programme or status"></label></div>'+
    '<div id="student-directory">'+list+'<p class="reg-intro" id="no-students" hidden>No matching students.</p></div>','reg-panel');
}
document.addEventListener('input',e=>{
  if(e.target.id!=='student-search')return;
  const lines=[...document.querySelectorAll('#student-directory .reg-line')];
  for(const line of lines)line.hidden=!Workspace.matches(e.target.value,line.textContent);
  $('#no-students').hidden=lines.some(line=>!line.hidden);
});
function regInput(name,label,value='',attrs='required',type='text'){
  return `<label>${label}<input type="${type}" name="${name}" value="${esc(value)}" ${attrs}></label>`;
}
function regSelect(name,label,items,value='',optional=false){
  const options=items.map(x=>Array.isArray(x)?x:[x.id,x.id+' · '+x.name]);
  return `<label>${label}<select name="${name}" ${optional?'':'required'}><option value="">${optional?'None':'Choose…'}</option>`+
    options.map(([key,title])=>`<option value="${esc(key)}" ${String(key)===String(value)?'selected':''}>${esc(title)}</option>`).join('')+'</select></label>';
}
const regNote=(name,label)=>`<label class="reg-wide">${label}<textarea name="${name}" rows="3" maxlength="500" required></textarea></label>`;
function studentField(data,field,value,label=profileLabels[field],name=field){
  if(field==='programme')return regSelect(name,label,data.programme,value);
  if(field==='status')return regSelect(name,label,data.statuses.map(x=>[x,x]),value);
  if(field==='year')return regInput(name,label,value,'required min="1" max="12"','number');
  return regInput(name,label,value,field==='phone'?'maxlength="24"':'required maxlength="80"');
}
function regForm(title,op,content,submit,values={},hint=''){
  actionState={action:'registry',op,values,series:snapshot.series,revision:snapshot.registry?.version,dirty:false};
  recordPage(title,(hint?'<p class="reg-help">'+esc(hint)+'</p>':'')+'<form id="registry-form">'+content+'</form>',
    cancel()+'<button id="reg-save" type="submit" form="registry-form" class="btn primary">'+submit+'</button>');
}
function setupForm(data,kind,id){
  const x=id?regLookup(data,kind,id):{};
  const uid=regInput('id',kind==='course'?'Course code':kind==='offering'?'Offering ID':'Code',id,
    'required maxlength="24" autocapitalize="characters" '+(id?'readonly':''));
  let fields=uid+(kind==='offering'?'':regInput('name',kind==='course'?'Course title':'Name',x.name,'required maxlength="100"'));
  let hint='Use a unique code beginning with a letter. Codes remain fixed after saving.';
  if(kind==='programme')fields+=regSelect('department','Department',data.department,x.department);
  if(kind==='course'){
    fields+=regSelect('programme','Programme',data.programme,x.programme)+regInput('credits','Credits',x.credits??3,'required min="1" max="60"','number')+
      regSelect('prerequisite','Prerequisite',data.course.filter(c=>c.id!==id),x.prerequisite,true);
    if(id)hint='Courses with registrations are locked to preserve historical results.';
  }
  if(kind==='term'){
    fields+=regInput('year','Academic year',x.year,'required maxlength="20" placeholder="2027/28"')+
      [['start','Term starts'],['end','Term ends'],['opens','Registration opens'],['closes','Registration closes']].map(([field,label])=>
      regInput(field,label,x[field],'required','date')).join('');
    hint='Dates use Addis Ababa time. Registration can begin before the term starts and must close by the end of the term.';
  }
  if(kind==='section')fields+=regSelect('term','Term',data.term,x.term);
  if(kind==='offering'){
    fields+=regSelect('code','Course',data.course,x.code)+regSelect('section','Section',
      data.section.map(s=>[s.id,s.term+' · '+s.name+' ('+s.id+')']),x.section)+
      '<div id="instructor-field"></div>'+regInput('capacity','Seat capacity',x.capacity??30,'required min="1" max="9999"','number')+
      regSelect('published','Visibility',[['0','Draft'],['1','Published']],x.published??0);
    hint='Choose a course to see active instructors in its department. Drafts stay private until published.';
  }
  regForm((id?'Edit ':'Add ')+kind,kind,fields,id?'Save changes':'Save '+kind,{edit:!!id},hint);
  if(kind==='offering'){
    const select=$('#registry-form [name=code]');
    function instructors(){
      const dept=regLookup(data,'course',select.value)?.department;
      const choices=data.instructors.filter(p=>p.department===dept);
      $('#instructor-field').innerHTML=regSelect('instructor','Instructor',choices,x.instructor)+
        (dept&&!choices.length?'<small>Ask an Administrator to assign an instructor to this department.</small>':'');
    }
    select.onchange=instructors;
    instructors();
  }
}
function historyPage(data,id){
  const items=data.changes.filter(e=>!id||e.target===id&&/^(student|correction)\./.test(e.action));
  const changes=items.map(e=>{
    const diff=Object.keys(e.after).filter(k=>e.before?.[k]!==e.after[k]&&e.after[k]!=null);
    return `<details class="reg-event"><summary><b>${esc(e.target+' · '+e.action.replace('.',' '))}</b><small>${esc(e.actor)} · ${regDate(e.time)}</small></summary>`+
      regInfo(diff.map(k=>[k[0].toUpperCase()+k.slice(1),(e.before?.[k]??'—')+' → '+e.after[k]]))+'</details>';
  }).join('');
  recordPage('Change history',changes||'<p>No academic changes yet.</p>',button('close','Close','btn secondary'));
}
function registryAction(op,id){
  const data=view().registry;
  if(['room','lesson','removeLesson','policy','clearance','priorPass','add','drop','cancelPlan'].includes(op))return schedulingAction(op,id);
  const registrar=role()==='Registrar';
  if(!registrar&&!['request','review'].includes(op))return;
  if(Object.hasOwn(setupLabels,op))return setupForm(data,op,id);
  if(op==='history')return historyPage(data,id);
  if(op==='details'){
    const student=regLookup(data,'students',id);
    recordPage('Student details',studentDetails(data,student)+gpaSummary(view().assessment.gpas[id])+'<h3>Published results</h3>'+resultsFor(data,id),
      regButton('history','Change history','btn secondary',id)+regButton('student','Edit student','btn primary',id));
  }
  if(op==='activate'){
    const term=regLookup(data,'term',id);
    regForm('Activate term','activate',note('Make '+term.name+' the current term? Portals will switch to its published offerings. Previous registrations stay in their original term. You can reactivate it later.'),
      'Activate term',{id});
  }
  if(op==='publish'){
    const x=regLookup(data,'offering',id);
    regForm('Publish offering','offering',note('Publish '+x.code+' for '+x.section+' with '+x.instructor+' and '+x.capacity+' seats?'),
      'Publish offering',{id,code:x.code,section:x.section,instructor:x.instructor,capacity:x.capacity,edit:true,published:true});
  }
  if(op==='student'){
    const x=id?regLookup(data,'students',id):{year:1,status:'Active'};
    const fields=regInput('id','Student ID',id,'required minlength="3" maxlength="20" '+(id?'readonly':''))+
      Object.keys(profileLabels).map(field=>studentField(data,field,x[field])).join('');
    regForm(id?'Edit student':'Add student','student',fields,'Save student',{edit:!!id},
      'Use the student’s account ID. A student record does not create or change a sign-in account.');
  }
  if(op==='import'){
    const template='id,name,programme,year,status,phone\nST100,Liya Alemu,CSE,1,Active,\n';
    regForm('Import students','import',`<div class="reg-wide"><a class="text-link" download="students.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent(template)}">Download CSV template</a>
      <p>Use a programme code and choose ${esc(data.statuses.slice(0,-1).join(', '))} or Graduated. Phone is optional. Existing saved records are skipped.</p></div>
      <label class="reg-wide">CSV file<input type="file" name="file" accept=".csv,text/csv" required></label>`,
      'Import valid rows',{},'Choose a UTF-8 file up to 48 KB. Valid rows are saved immediately. You will see a list of rejected rows.');
  }
  if(op==='request'&&!registrar){
    const student=data.students[0];
    regForm('Request correction','request',regSelect('field','Detail to change',Object.entries(profileLabels))+
      '<div id="proposed-field"></div>'+regNote('reason','Explain the correction'),'Send request');
    const select=$('#registry-form [name=field]');
    select.onchange=()=>{
      const field=select.value;
      $('#proposed-field').innerHTML=field?studentField(data,field,'','Requested value','proposed')+
        '<small>Current value · '+esc(student[field]||'Empty')+'</small>':'';
    };
  }
  if(op==='review'){
    const x=regLookup(data,'corrections',Number(id));
    if(!x)return;
    const fields=[['Student',x.student],['Field',profileLabels[x.field]],['Original',x.original],['Requested',x.proposed],
      ['Reason',x.reason],['Submitted',regDate(x.submitted)],['Status',x.status]];
    if(registrar&&x.status==='Pending'){
      fields.push(['Current value',regLookup(data,'students',x.student)?.[x.field]]);
      regForm('Review correction','review','<div class="reg-wide">'+regInfo(fields)+'</div>'+
        regSelect('decision','Decision',[['Approved','Approve and apply change'],['Rejected','Reject']])+regNote('response','Note to student'),
        'Save decision',{id:x.id});
    }else{
      if(x.reviewed)fields.push(['Decision note',x.response],['Reviewed',regDate(x.reviewed)]);
      recordPage('Correction request',regInfo(fields),button('close','Close','btn secondary'));
    }
  }
}
async function saveRegistry(form){
  const draft=actionState;
  if(!draft||working||discarding)return;
  const body=new FormData(form);
  const fields=Object.fromEntries(body);
  if(draft.op==='add'){
    fields.offerings=body.getAll('offerings');
    if(!fields.offerings.length)return warn('Select one or more available courses.');
  }
  for(const key of ['clearance','approval','restrict_programme','cleared','passed']){
    if(key in fields)fields[key]=fields[key]==='1';
  }
  const save=$('#reg-save');
  working=true;
  save.disabled=true;
  warn('');
  try{
    if(fields.file&&!api.pending){
      if(fields.file.size>48000)throw Error('Choose a CSV file up to 48 KB.');
      fields.csv=new TextDecoder('utf-8',{fatal:true}).decode(await fields.file.arrayBuffer());
      delete fields.file;
    }
    if(fields.published!==undefined)fields.published=fields.published==='1';
    let values={...draft.values,...fields,series:draft.series,revision:draft.revision};
    let operation='registry.'+draft.op;
    if(['components','grading'].includes(draft.op)){
      operation=draft.op;
      values={...draft.values,series:draft.series};
      if(operation==='grading'){
        values.repeats=fields.repeats;
        values.bands=partValues().map(([letter,min,points])=>[min,letter,points]);
      }else values.components=partValues().map(([name,maximum,weight])=>({name,maximum,weight}));
    }
    if(api.pending&&draft.pending!==api.pending){
      warn('An earlier save is unconfirmed. Use Refresh records before starting another change.');
      return;
    }
    const next=api.pending?await api.retry():await api.change(operation,values);
    snapshot=next;
    announce();
    closePage();
    render();
    const summary=next.registry?.imported;
    if(summary){
      const rejected=summary.errors.map(x=>'<li>Row '+x.row+' · '+esc(x.message)+'</li>').join('');
      recordPage('Import results',note(summary.accepted+' imported · '+summary.errors.length+' rejected',rejected?'amber':'green')+
        (rejected?'<ol class="reg-errors">'+rejected+'</ol>':''),button('close','Back to students','btn primary'));
    }else{
      const notices={add:next.schedule?.policy.approval?'Request sent. Seats are reserved pending approval.':'Registration confirmed.',
        drop:'Course dropped. The seat is available again.',cancelPlan:'Request cancelled. Reserved seats released.'};
      flash(notices[draft.op]||(draft.op==='request'?'Correction request sent.':draft.op==='review'?'Decision saved.':'Changes saved.'));
      $('#main').focus({preventScroll:true});
    }
  }catch(err){
    if(api.pending){
      draft.pending=api.pending;
      for(const field of form.elements)field.disabled=true;
      save.textContent='Retry previous save';
      warn('Could not confirm the save. Retry the same request or refresh to check its outcome.');
    }else if(!api.version){
      warn(err.message+' Refresh records before trying again.');
      $('#error').append(document.createRange().createContextualFragment(button('refresh','Refresh records','btn secondary')));
    }else warn(err.message);
  }finally{
    working=false;
    save.disabled=!api.version&&!api.pending;
  }
}
