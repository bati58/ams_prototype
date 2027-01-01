// My sample uses the active registration rules supplied by its data source.
const weekdays=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
const timetableLabel=x=>weekdays[x.day-1]+' '+x.start+'–'+x.end+' · '+x.location;
const planTone=status=>({Approved:'green',Pending:'amber',Rejected:'gray',Cancelled:'gray',Dropped:'gray'})[status];
function timetablePage(v){
  const registrar=role()==='Registrar',s=v.schedule;
  const tools=registrar?regButton('room',icon('Plus',16)+'Add room')+
    regButton('lesson',icon('Plus',16)+'Schedule class','btn primary'):'';
  const heading=regHead(registrar?'Timetables':'My timetable',v.currentTerm.name+' · Weekly schedule · Addis Ababa time',tools);
  const tabs=registrar?'<div class="reg-tabs">'+[['sessions','Sessions'],['rooms','Rooms']].map(([key,label])=>
    button('go:timetable:'+key,label,'reg-tab','aria-pressed="'+((filter||'sessions')===key)+'"')).join('')+'</div>':'';
  if(registrar&&filter==='rooms')return heading+tabs+panel('Teaching rooms','',s.rooms.map(x=>regLine(x.name,x.id+' · '+x.capacity+' seats',
      regButton('room','Edit','btn tint',x.id),'','Building2')).join('')||
      empty('Building2','No rooms yet','Add a room before scheduling the first class.'),'reg-panel');
  const days=weekdays.map((day,i)=>{
    const list=s.sessions.filter(x=>x.day===i+1);
    if(!list.length)return '';
    return `<section class="panel day-agenda"><h2>${day}</h2>${list.map(x=>{
      const person=registrar?regLookup(v.registry,'instructors',x.instructor):people[x.instructor];
      const instructor=role()==='Instructor'?'':' · '+(person?.name||'Unassigned');
      return `<div class="lesson"><div class="lesson-time">${x.start} – ${x.end}</div>
        <div><h3>${esc(x.code+' · '+x.title)}</h3><small>${esc('Section '+x.section+' · '+x.location+instructor)}</small></div>
        ${registrar?'<div class="reg-controls">'+regButton('lesson','Edit','btn tint',x.id)+regButton('removeLesson','Remove','btn secondary',x.id)+'</div>':''}</div>`;
    }).join('')}</section>`;
  }).join('');
  const hint=registrar?'Add a room, then choose a course offering, weekday and time.':
    role()==='Student'?'Your scheduled classes will appear here after registration is confirmed.':'Your scheduled teaching sessions will appear here.';
  return heading+tabs+(days||panel('Weekly schedule','',empty('CalendarDays','No scheduled classes',hint)));
}
function planRows(s,student){
  const list=s.plans;
  return list.map((r,index)=>{
    const pending=r.status==='Pending';
    const decisions=r.decision?' · '+r.department+' '+r.decision.toLowerCase()+' · '+r.reason:'';
    const title=r.code+' · '+r.title+' · Section '+r.section;
    const details=(student?'':r.student+' · ')+'Request #'+r.id+' · '+regDate(r.submitted)+decisions;
    const cancel=student&&pending&&list[index-1]?.id!==r.id?regButton('cancelPlan','Cancel request','btn secondary',r.id):'';
    return regLine(title,details,cancel,pill(r.status,planTone(r.status)),'ClipboardCheck');
  }).join('')||'<p class="reg-intro">No registration changes this term.</p>';
}
function creditRange(p){
  if(p.minimum&&p.maximum)return p.minimum===p.maximum?p.minimum+' credits required':p.minimum+'–'+p.maximum+' credits';
  return p.minimum?'At least '+p.minimum+' credits':p.maximum?'Up to '+p.maximum+' credits':'No credit limits';
}
function ruleDetails(s){
  const p=s.policy;
  return regInfo([['Credit load',creditRange(p)],
    ['Programme',p.restrict_programme?'Matching programme only':'Open across programmes'],
    ['Clearance',p.clearance?(s.standing?.cleared?'Confirmed':role()==='Student'?'Required · not cleared':'Required'):'Not required'],
    ['Department approval',p.approval?'Required':'Direct registration'],
    ['Add/drop deadline',s.practice?'Open for unassessed courses':p.deadline||'No deadline set · dropping disabled']]);
}
function rulesPage(v){
  const s=v.schedule;
  const tabs=[['rules','Term rules'],['students','Student eligibility'],['requests','Registrations']];
  const head=regHead('Registration rules',v.currentTerm.name+' · '+s.today+' · Addis Ababa time',regButton('policy','Edit rules','btn primary'))+
    '<div class="reg-tabs">'+tabs.map(([k,label])=>button('go:policy:'+k,label,'reg-tab','aria-pressed="'+((filter||'rules')===k)+'"')).join('')+'</div>';
  if(filter==='requests')return head+panel('Registration activity','',planRows(s,false),'reg-panel');
  if(filter==='students')return head+panel('Clearance and prior passes','',v.registry.students.filter(x=>x.linked).map(x=>{
    const st=s.standing[x.id];
    return regLine(x.name,x.id+' · '+x.programme+' · Prior passes · '+(st.passes.join(', ')||'None'),
      regButton('clearance','Clearance','btn tint',x.id)+regButton('priorPass','Prior pass','btn secondary',x.id),
      pill(st.cleared?'Cleared':'Not cleared',st.cleared?'green':'gray'),'UserRound');
  }).join('')||'<p class="reg-intro">No linked student accounts.</p>','reg-panel');
  const term=regLookup(v.registry,'term',v.currentTerm.id);
  return head+panel('Current term',regButton('history','Change history','text-link'),ruleDetails(s)+
    '<p class="reg-intro">'+esc(term.opens?'Registration runs from '+term.opens+' through '+term.closes+'.':'This sample has an open registration window.')+
    ' '+link('go:setup:term','Manage dates')+'</p>','reg-panel')+
    note('Limits apply to new registrations and changes. Pending requests hold seats and credits until all departments approve, one rejects or the student cancels.');
}
function addDropPage(v){
  const s=v.schedule,p=s.policy;
  const head=regHead('Add / drop',v.currentTerm.name+' · '+s.confirmed+' confirmed credits · '+s.reserved+' pending credits',
    regButton('add',icon('Plus',17)+'Add courses','btn primary'));
  const active=v.rows.map(r=>{
    const c=course(r.offering);
    const reason=!s.practice&&!p.deadline?'The Registrar must set an add/drop deadline.':
      p.deadline&&s.today>p.deadline?'The add/drop deadline has passed.':
      c.opens&&s.today<c.opens?'Registration has not opened.':
      !r.dropVersion?'Only unassessed courses can be dropped.':
      s.confirmed-c.credits<p.minimum?'Dropping would take you below the minimum credit load.':'';
    const action=reason?pill('Locked','gray'):regButton('drop','Drop','btn secondary',r.offering);
    return regLine(c.title,classLabel(c)+' · '+c.credits+' credits'+(reason?' · '+reason:''),action,'','BookOpen');
  }).join('');
  return head+panel('Confirmed courses',s.practice?link('go:registrations','My registrations'):link('go:timetable','My timetable'),active||'<p class="reg-intro">No confirmed courses this term.</p>','reg-panel')+
    panel('Requests and decisions','',planRows(s,true),'reg-panel')+panel('Term rules','',ruleDetails(s),'reg-panel');
}
function schedulingAction(op,id){
  const v=view(),s=v.schedule,data=v.registry,term=v.currentTerm.id;
  const form=(title,fields,submit,values={},hint='')=>regForm(title,op,fields,submit,{term,...values},hint);
  const toggle=(field,title,value)=>regSelect(field,title,[['0','No'],['1','Yes']],value?1:0);
  if(role()==='Student'){
    if(op==='add'){
      const choices=v.offerings.filter(c=>!c.registered&&!c.pending).map(c=>{
        const schedule=s.classes.filter(x=>x.offering===c.offering).map(timetableLabel).join(' · ');
        const why=c.blocked||(c.status==='Full'?'No seats available':!c.qualified?'Requires '+c.prerequisite:'');
        return `<label class="plan-option"><input type="checkbox" name="offerings" value="${esc(c.offering)}" ${why?'disabled':''}>
          <span>${esc(classLabel(c)+' · '+c.title)}<small>${esc(c.credits+' credits · '+c.left+(c.left===1?' seat left':' seats left')+(schedule?' · '+schedule:''))}</small>${why?'<small>'+esc(why)+'</small>':''}</span></label>`;
      }).join('');
      if(!choices)return recordPage('Add courses',note('There are no other published courses in this term.'),cancel());
      form('Add courses','<div class="reg-wide">'+choices+'</div>',s.policy.approval?'Request approval':'Confirm registration',{},
        'Select one or more sections. This request is saved together. '+(s.policy.approval?'All relevant departments must approve. ':'')+
        creditRange(s.policy)+'.');
    }
    if(op==='drop'){
      const c=course(id),r=v.rows.find(x=>x.offering===id);
      if(!r?.dropVersion)return;
      form('Drop course',note('Drop '+classLabel(c)+' and release the seat? You will lose this place.','amber'),'Confirm drop',
        {offering:id,version:r.dropVersion});
    }
    if(op==='cancelPlan')form('Cancel request',note('Cancel request #'+id+'? This releases all its reserved seats.','amber'),'Release seats',{id});
    return;
  }
  if(role()!=='Registrar')return;
  if(op==='room'){
    const room=regLookup(s,'rooms',id)||{};
    form(id?'Edit room':'Add room',regInput('id','Room code',id,'required maxlength="24" '+(id?'readonly':''))+
      regInput('name','Building and room',room.name,'required maxlength="100"')+regInput('capacity','Seats',room.capacity,'required min="1" max="9999"','number'),
      'Save room',{edit:!!id});
  }
  if(op==='lesson'){
    const lesson=regLookup(s,'sessions',Number(id))||{};
    if(!s.rooms.length)return recordPage('Schedule class',note('Create a room before scheduling a class.'),cancel()+regButton('room','Add room','btn primary'));
    const offerings=data.offering.filter(o=>regLookup(data,'section',o.section).term===term&&(!id||o.id===lesson.offering));
    if(!offerings.length)return recordPage('Schedule class',note('Add a course offering for this term first.'),primary('go:setup:offering','Open offerings'));
    const sections=offerings.map(o=>[o.id,o.code+' · '+o.section+' · '+o.instructor+' · '+o.capacity+' seats'+(o.published?'':' · Draft')]);
    form(id?'Edit session':'Schedule class',regSelect('offering','Course, section and instructor',sections,lesson.offering)+
      regSelect('room','Room',s.rooms.map(r=>[r.id,r.name+' · '+r.capacity+' seats']),lesson.room)+
      regSelect('day','Weekday',weekdays.map((day,i)=>[i+1,day]),lesson.day)+
      regInput('start','Start',lesson.start,'required','time')+regInput('end','End',lesson.end,'required','time'),
      'Save session',id?{id}:{},'Sessions repeat weekly in the active term. Instructors come from Academic setup. Times are local to Addis Ababa.');
  }
  if(op==='removeLesson'){
    const x=regLookup(s,'sessions',Number(id));
    form('Remove session',note('Remove '+x.code+' on '+timetableLabel(x)+'? Enrolments are preserved.','amber'),
      'Remove session',{id,offering:x.offering});
  }
  if(op==='policy'){
    const p=s.policy;
    form('Edit registration rules',regInput('minimum','Minimum credits',p.minimum,'required min="0" max="999"','number')+
      regInput('maximum','Maximum credits',p.maximum??'','min="1" max="999" placeholder="No maximum"','number')+
      toggle('restrict_programme','Require matching programme',p.restrict_programme)+toggle('clearance','Require clearance',p.clearance)+
      toggle('approval','Require department approval',p.approval)+regInput('deadline','Add/drop deadline',p.deadline??'','','date'),
      'Save rules',{},'Applies to '+v.currentTerm.name+'. A blank deadline disables drops. Additions must satisfy the registration window and any deadline. Dates include the final day.');
  }
  if(op==='clearance')form('Student clearance',toggle('cleared','Cleared for registration',s.standing[id].cleared),
    'Save clearance',{student:id},id+' · '+v.currentTerm.name);
  if(op==='priorPass')form('Record prior pass',regSelect('course','Course',data.course)+
    regSelect('passed','Prior pass',[['1','Record pass'],['0','Remove pass']]),'Save prior pass',{student:id},
    id+' · A recorded pass counts across terms. Published marks stay unchanged.');
}
