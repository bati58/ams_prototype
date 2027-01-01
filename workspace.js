// Phase 3 · Derive navigation, tasks and search results from the selected view.
// Never index the full store. Student views contain no review notes or hidden marks.
const Workspace=(()=>{
  const sections={
    Student:[['Academics','courses','registrations','results']],
    Instructor:[['Teaching','classes','roster'],['Assessment','marks','returned','submitted']],
    Registrar:[['Academic review','review','returned'],['Records','published','events']]
  };
  function groups(role) {
    return [['Overview','dashboard','tasks'],...sections[role]];
  }
  const matches=(input,...fields)=>{
    const text=fields.join(' ').toLowerCase();
    return input.trim().toLowerCase().split(/\s+/).every(word=>text.includes(word));
  };
  const label={ready:'Ready',waiting:'Waiting',blocked:'Blocked',done:'Completed'};
  const key=x=>x.offering||x.code;
  function tasks(v,role,people){
    const list=[];
    if(role==='Student'){
      for(const c of v.offerings){
        const r=v.rows.find(x=>key(x)===key(c));
        let group,verb,description,priority;
        if(r?.state==='Published'){
          group='done';verb='View result';description='Your mark is published and ready to view.';priority=4;
        }else if(r){
          group='waiting';verb='View place';description='Seat confirmed. Your mark is awaiting publication.';priority=3;
        }else if(c.pending){
          group='waiting';verb='View request';description='Seat reserved pending department approval.';priority=2;
        }else if(c.status==='Eligible'){
          group='ready';verb='Register';description=c.left===1?'One seat left. Review the course before confirming.':c.left+' seats available. You meet the prerequisites.';priority=c.left===1?0:1;
        }else{
          group='blocked';verb='Details';priority=2;
          description=c.blocked||(c.status==='Full'?'All seats are taken. Choose another eligible course.':'A previous pass in '+c.prerequisite+' is required.');
        }
        list.push({code:c.code,title:c.title+(c.sectionName?' · '+c.sectionName:''),group,verb,description,priority,action:'course:'+key(c),icon:c.icon,tone:c.tone});
      }
    }else{
      const instructor=role==='Instructor';
      for(const r of v.rows){
        const c=v.offerings.find(x=>key(x)===key(r));
        const t={code:r.code,id:r.id,title:people[r.student].name+' · '+c.title,person:r.student,version:r.version,state:r.state,
          priority:4,group:'done',action:'record:'+r.id,icon:'BadgeCheck',tone:'teal',verb:'Details',description:'Published. Direct changes are locked.'};
        if(r.state==='Returned'){
          Object.assign(t,{description:r.reason,icon:'Undo2',tone:'amber',priority:instructor?0:2,group:instructor?'ready':'waiting'});
          if(instructor)Object.assign(t,{verb:'Correct',action:'mark:'+r.id});
        }
        if(r.state==='Registered'){
          Object.assign(t,{group:instructor?'ready':'waiting',icon:'NotebookPen',tone:'blue',priority:instructor?1:3,
            description:instructor?'Enter the first mark for this student.':c.instructor?'Waiting for a mark from '+people[c.instructor].name+'.':'Instructor assignment needed.'});
          if(instructor)Object.assign(t,{verb:'Enter mark',action:'mark:'+r.id});
        }
        if(r.state==='Submitted'){
          const reason=v.events.find(e=>e.id===r.id&&e.state==='Returned')?.reason;
          Object.assign(t,{priority:instructor?2:reason?0:1,group:instructor?'waiting':'ready',icon:'ClipboardList',tone:'purple',
            description:instructor?'Submitted for Registrar review. Changes require a return.':reason?'Revised submission. Last return — '+reason:'Review the submitted mark before release.'});
          if(r.submissions&&!r.departmentApproved)Object.assign(t,{group:'waiting',priority:2,
            description:'Awaiting department approval for v'+r.version+'. The Registrar can return it for correction.'});
          if(!instructor)Object.assign(t,{verb:'Review',action:'review:'+r.id});
        }
        list.push(t);
      }
    }
    return list.sort((a,b)=>a.priority-b.priority||a.code.localeCompare(b.code));
  }
  function index(v,role,people,pages) {
    const items=Object.entries(pages).map(([id,[icon,title]])=>({title,icon,action:'go:'+id,kind:'Pages',hint:role+' portal'}));
    for(const c of v.offerings){
      const student=role==='Student', instructor=role==='Instructor';
      if(!student&&!instructor)continue;
      items.push({icon:c.icon,title:c.title,hint:c.code+(c.sectionName?' · '+c.sectionName:'')+' · '+(student?people[c.instructor]?.name||'Unassigned':'Class list'),kind:'Courses',
        action:student?'course:'+key(c):'go:roster:'+key(c)});
    }
    if(role!=='Student'){
      for(const t of tasks(v,role,people)){
        items.push({title:t.title,hint:t.person+' · '+t.code+' · '+t.state+' · v'+t.version,kind:'Records',icon:t.icon,action:t.action});
      }
    }
    return items;
  }
  return {tasks,matches,index,groups,label};
})();
if(typeof module!=='undefined')module.exports=Workspace;
