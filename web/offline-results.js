// Assessment history belongs to the registration. A new submission never
// replaces the student's last release until the Registrar publishes it.
function offlineResults(db,cat,all,term){
  const {rows,events}=db.academic;
  const policy=cat.scales[0];
  const single=[{name:'Final mark',maximum:100,weight:100}];
  const check=(ok,msg)=>requireValue(ok,400,msg);
  const access=ok=>requireValue(ok,403,'Outside your role or assignment.');
  const current=ok=>requireValue(ok,409,'This record changed. Refresh before continuing.');
  const round=x=>Math.round((x+Number.EPSILON)*100)/100;
  const units=x=>Math.round(x*100);
  function decimal(value,min,max){
    check(/^\d{1,4}(\.\d{1,2})?$/.test(String(value))&&+value>=min&&+value<=max,
      'Use a value from '+min+' to '+max+' with up to two decimal places.');
    return +value;
  }
  function plan(id){
    const spec=cat.components[id]||{revision:0,components:single};
    return {...spec,locked:rows.some(r=>rowOffering(r)===id&&r.submissions.length)};
  }
  function submission(parts,version,scale,actor,submitted,amendment=''){
    const total=Model.weightedTotal(parts);
    const [,grade,points]=scale.bands.find(([min])=>total>=min);
    return {parts,version,total,scale:scale.version,grade,points,actor,submitted,amendment,decisions:[]};
  }
  function importMarks(){
    for(const r of rows){
      r.offering=rowOffering(r);
      r.submissions=[];
      if(r.mark==null)continue;
      const log=events.filter(e=>e.id===r.id);
      const sent=log.filter(e=>e.state==='Submitted').at(-1),last=log.at(-1);
      const s=submission([{...single[0],score:r.mark}],sent.version,policy,sent.actor,sent.time);
      s.legacy=true;
      const review=db.departmentReviews?.[r.id];
      if(review?.version===sent.version)s.decisions.push({...review,stage:'Department',decided:review.time});
      if(last.state!=='Submitted'&&review?.actor!==last.actor){
        s.decisions.push({stage:'Registrar',actor:last.actor,decision:last.state==='Published'?'Approved':'Returned',
          decided:last.time,note:last.reason});
      }
      r.submissions.push(s);
      if(r.state==='Published')r.released=s;
    }
  }
  function setScale(d){
    current(d.version===policy.version);
    check(['all','best','latest'].includes(d.repeats)&&Array.isArray(d.bands)&&d.bands.length>=2&&d.bands.length<=20,
      'Choose a repeat rule and at least two grade bands.');
    const bands=d.bands.map(([min,label,points])=>[decimal(min,0,100),String(label).trim(),decimal(points,0,10)]);
    check(bands.at(-1)[0]===0&&bands.every(([min,label,value],i)=>/^[\p{L}\d+−.-]{1,10}$/u.test(label)&&
      (!i||min<bands[i-1][0]&&value<=bands[i-1][2]))&&new Set(bands.map(b=>b[1])).size===bands.length,
      'Use distinct grades in descending order, ending at zero.');
    cat.scales.unshift({version:policy.version+1,created:now(),actor:user,bands,repeats:d.repeats});
  }
  function configure(d){
    const spec=plan(d.offering);
    current(!spec.locked&&spec.revision===d.revision);
    check(Array.isArray(d.components)&&d.components.length&&d.components.length<=12,'Enter one to twelve components.');
    const components=d.components.map(x=>({name:String(x.name).trim(),weight:decimal(x.weight,.01,100),maximum:decimal(x.maximum,.01,9999)}));
    check(components.every(x=>x.name&&x.name.length<=60)&&new Set(components.map(x=>x.name.toLowerCase())).size===components.length,
      'Give each component a different name.');
    check(components.reduce((n,x)=>n+units(x.weight),0)===10000,'Weights must add up to 100%.');
    cat.components[d.offering]={revision:spec.revision+1,components};
  }
  function transition(r,state,reason=''){
    r.state=state;
    r.version++;
    r.reason=reason;
    events.push({seq:events.length+1,id:r.id,offering:rowOffering(r),actor:user,state,version:r.version,reason,time:now()});
  }
  function submit(r,d,amend){
    current(amend?r.state==='Published':Model.editable(r));
    const spec=plan(rowOffering(r)),scale=r.released?cat.scales.find(x=>x.version===r.released.scale):policy;
    current((d.scale==null||d.scale===scale.version)&&(d.revision??0)===spec.revision);
    const scores=d.scores??[Model.validateMark(d.mark)];
    check(Array.isArray(scores)&&scores.length===spec.components.length,'Enter a score for every component.');
    const parts=spec.components.map((part,i)=>({...part,score:decimal(scores[i],0,part.maximum)}));
    const reason=r.released?String(d.reason||'').trim():'';
    check(!r.released||reason&&reason.length<=Model.reasonLimit,'Enter the amendment reason.');
    const s=submission(parts,r.version+1,scale,user,now(),reason);
    r.submissions.unshift(s);
    r.mark=s.total;
    transition(r,'Submitted');
  }
  // The original single-mark rehearsal can still be completed without H01.
  const direct=r=>!r.released&&!cat.components[rowOffering(r)];
  function decide(r,stage,decision,note){
    const s=r.submissions[0];
    current(Model.reviewable(r)&&s?.version===r.version);
    const head=stage==='Department';
    if(head)current(!s.decisions.length);
    else if(decision==='Approved')current(direct(r)||s.decisions[0]?.decision==='Approved');
    check(['Approved','Returned'].includes(decision),'Choose a review decision.');
    const reason=head||decision==='Returned'?ComponentStates.reason(note):'';
    s.decisions.push({stage,actor:user,decision,note:reason,decided:now()});
    if(decision==='Returned')transition(r,'Returned',reason);
    else if(!head){
      r.released=copy(s);
      transition(r,'Published');
    }
  }
  function review(profile,d,courses){
    const r=lookup(rows,d.id);
    current(d.series===db.academic.series&&r&&r.version===d.version);
    access(profile.role==='Head of Department'&&lookup(courses,rowOffering(r))?.department===profile.department);
    decide(r,'Department',d.decision,d.reason);
  }
  function apply(op,d,profile,courses){
    const teacher=profile.role==='Instructor';
    if(op==='grading'){
      access(profile.role==='Registrar');
      return setScale(d);
    }
    if(op==='components'){
      access(teacher&&lookup(courses,d.offering)?.instructor===user);
      return configure(d);
    }
    const r=lookup(rows,d.id);
    current(r&&r.version===d.version&&lookup(courses,rowOffering(r)));
    if(op==='submit'||op==='amend'){
      access(teacher&&lookup(courses,rowOffering(r)).instructor===user);
      return submit(r,d,op==='amend');
    }
    access(profile.role==='Registrar'&&['return','publish'].includes(op));
    decide(r,'Registrar',op==='return'?'Returned':'Approved',d.reason);
  }
  function rowView(r,student){
    const base={id:r.id,student:r.student,offering:rowOffering(r),code:r.code};
    if(student)return {...base,state:r.released?'Published':'Registered',mark:r.released?.total??null,grade:r.released?.grade,
      dropVersion:r.state==='Registered'?r.version:undefined};
    const out={...r,...base};
    if(r.released)out.originalPolicy=cat.scales.find(x=>x.version===r.released.scale);
    if(r.state==='Submitted'){
      const approval=r.submissions[0].decisions[0];
      out.departmentApproved=approval?.decision==='Approved';
      if(approval)out.offlineApproval=approval;
      if(direct(r)&&!approval)delete out.submissions;
    }
    return out;
  }
  function results(){
    return rows.filter(r=>r.released).map(r=>{
      const c=lookup(all,rowOffering(r)),s=r.released;
      return {student:r.student,id:r.id,code:c.code,title:c.title,section:c.sectionName,credits:c.credits,
        termId:c.term,term:c.termName,mark:s.total,grade:s.grade,points:s.points,scale:s.scale,parts:s.parts,legacy:s.legacy};
    });
  }
  function gpa(attempts){
    function totals(items){
      const credits=items.reduce((total,r)=>total+r.credits,0);
      const points=items.reduce((n,r)=>n+units(r.points)*r.credits,0);
      return {credits,quality:points/100,gpa:credits?Math.round(points/credits)/100:null};
    }
    const semesters=[],included=new Map();
    const terms=[...cat.term].sort((a,b)=>(a.start||'').localeCompare(b.start||''));
    for(const t of terms){
      const list=attempts.filter(r=>r.termId===t.id);
      if(!list.length)continue;
      for(const x of list){
        const key=policy.repeats==='all'?x.id:x.code;
        if(policy.repeats!=='best'||!included.has(key)||included.get(key).points<=x.points)included.set(key,x);
      }
      semesters.push({id:t.id,name:t.name,...totals(list),cumulative:totals([...included.values()])});
    }
    const counted=[...included.values()];
    return {included:counted.map(r=>r.id),cumulative:totals(counted),semesters};
  }
  function report(profile,msg,students){
    const date=academicToday(),kind=msg.kind,role=profile.role;
    if(kind==='transcript'){
      access(role==='Student'&&(!msg.student||msg.student===user)&&msg.format==='view');
      const student=lookup(students,user),items=results().filter(r=>r.student===user);
      const progress=gpa(items);
      for(const item of items)item.included=progress.included.includes(item.id);
      return {date,student:user,name:student.name,programme:student.programme,items,gpa:progress,repeats:policy.repeats};
    }
    access(['Registrar','Head of Department','Instructor'].includes(role));
    const selected=msg.term?lookup(cat.term,msg.term):term;
    check(selected&&['enrolment','performance'].includes(kind)&&['view','csv'].includes(msg.format),'Choose a valid report and term.');
    const scope=role==='Registrar'?'All departments':role==='Instructor'?'My assigned classes':profile.department+' department';
    const courses=all.filter(c=>c.published&&c.term===selected.id&&
      (role==='Registrar'||(role==='Instructor'?c.instructor===user:c.department===profile.department)));
    const columns=kind==='enrolment'?
      [['capacity','Capacity'],['enrolled','Enrolled'],['reserved','Reserved'],['available','Available']]:
      [['enrolled','Enrolled'],['released','Released'],['pending','Unreleased'],['passed','Passed'],
        ['failed','Failed'],['average','Mean mark'],['rate','Pass rate (%)']];
    function totals(items){
      const ids=new Set(items.map(c=>c.id));
      const capacity=items.reduce((n,c)=>n+c.capacity,0);
      const enrolled=rows.filter(r=>Model.active(r)&&ids.has(rowOffering(r)));
      const reserved=cat.plans.filter(x=>x.status==='Pending').flatMap(x=>x.ids).filter(id=>ids.has(id)).length;
      const published=enrolled.filter(r=>r.released),released=published.length;
      const passed=published.filter(r=>r.released.points>0).length;
      const mean=sum=>released?round(sum/released):null;
      return {capacity,enrolled:enrolled.length,reserved,available:capacity-enrolled.length-reserved,released,
        passed,failed:released-passed,pending:enrolled.length-released,rate:mean(100*passed),
        average:mean(published.reduce((sum,r)=>sum+r.released.total,0))};
    }
    const items=courses.map(c=>({...c,section:c.sectionName,...totals([c])}));
    const summary=totals(courses);
    if(msg.format==='csv'){
      const lines=[['Term','Scope','Department','Course','Title','Section',...columns.map(c=>c[1])],
        ...[...items,summary].map(r=>[selected.name,scope,r.department||'Total',r.code,r.title,r.section,...columns.map(([k])=>r[k])])];
      const cell=x=>{
        const value=String(x??'').replaceAll('"','""');
        return '"'+(/^\s*[=+@-]/.test(value)?"'":'')+value+'"';
      };
      return new Blob(['\ufeff'+lines.map(row=>row.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});
    }
    return {kind,scope,term:selected,terms:cat.term,date,items,columns,totals:summary};
  }
  return {plan,apply,review,importMarks,results,rowView,gpa,report};
}
