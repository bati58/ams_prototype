// Only the currently selected view feeds the lists. No access to the browser store.
const RecordSets=(()=>{
  const labels={
    courses:['Course catalogue','Find an eligible course and confirm a seat.','BookOpen'],
    registrations:['Registration records','These are your confirmed places for the current term.','ClipboardCheck'],
    results:['Result records','Only published marks are shown. Open a course to see its result.','GraduationCap'],
    classes:['Assigned courses','Check enrolment and open the class list for an assigned course.','BookOpen'],
    roster:['Class register','Find a student or check the marking status of an assigned class.','Users'],
    marks:['New marks','Enter a whole number from 0 to 100 for each registered student.','NotebookPen'],
    submitted:['Submitted marks','These marks are with the Registrar. Only returned marks can be revised.','Send'],
    returned:['Returned marks','Review the feedback and current version for each correction.','Undo2'],
    review:['Pending decisions','Review the latest submission before returning or publishing a mark.','ClipboardList'],
    published:['Published results','Released marks are locked. Open a record to inspect its history.','BadgeCheck'],
    events:['Academic events','Trace accepted decisions by actor, version and record. Times are in UTC.','History']
  };
  const states={published:'Published',review:'Submitted',returned:'Returned',submitted:'Submitted',marks:'Registered'};
  const columns={
    courses:['title','instructor','seats','status','action'],
    registrations:['title','instructor','status','action'],
    results:['title','status','mark','action'],
    classes:['title','seats','progress','action'],
    roster:['student','code','status','mark','version','action'],
    marks:['student','code','status','version','action'],
    submitted:['student','code','mark','version','status','action'],
    returned:['student','code','reason','mark','version','action'],
    review:['student','code','mark','version','status','action'],
    published:['student','code','mark','version','status','action']
  };
  const names={title:'Course',student:'Student',instructor:'Instructor',code:'Course',seats:'Seats left',progress:'Mark entry',mark:'Mark',reason:'Return reason',status:'Status',version:'Version',action:'Action'};
  const compare=(a,b)=>typeof a==='number'&&typeof b==='number'?a-b:String(a).localeCompare(String(b),'en',{numeric:true});
  function read(v,role,page,people,options={}){
    const {query='',filter='',section='',order='',limit=5,offset=0}=options;
    const catalog=page==='courses'||page==='classes', event=page==='events', roster=page==='roster';
    const records=catalog?v.offerings:event?v.events:v.rows.filter(x=>!states[page]||x.state===states[page]);
    const data=records.map(record=>{
      const key=record.offering||(event?record.id.split('-').slice(1).join('-'):record.code);
      const c=v.offerings.find(o=>(o.offering||o.code)===key);
      const code=c.code;
      const student=event?record.id.split('-')[0]:record.student;
      const related=page==='classes'?v.rows.filter(r=>(r.offering||r.code)===key):[];
      const status=page==='courses'?c.status:page==='registrations'?'Registered':page==='results'&&record.state!=='Published'?'Awaiting publication':record.state;
      return {key,record,c,student,code,status,values:{
        title:c.title,student:people[student]?.name,instructor:people[c.instructor]?.name||'Unassigned',code,status,
        seats:page==='classes'?related.length:c.left,progress:related.filter(r=>r.state==='Registered'||r.state==='Returned').length,
        mark:record.mark,version:record.version,reason:record.reason
      }};
    });
    const input=query.trim().toLowerCase().split(/\s+/);
    const source=data.filter(r=>{
      if(roster&&section&&r.key!==section)return false;
      const e=r.record;
      const text=[r.code,r.c.title,r.c.sectionName,r.student,r.values.student,r.status,r.values.reason,
        event?e.actor:r.c.instructor,event?people[e.actor]?.name:r.values.instructor,
        e.version?'v'+e.version:'',page==='courses'?r.c.prerequisite:''].join(' ').toLowerCase();
      return input.every(k=>text.includes(k));
    });
    const key=page==='courses'?'status':roster||event||page==='results'?'state':'code';
    const tabs=page==='courses'?[['','All courses'],['Eligible','Eligible'],['Registered','Registered'],['Prerequisite','Prerequisite needed'],['Full','Full'],...(v.offerings.some(c=>c.status==='Closed')?[['Closed','Closed']]:[]),...(v.offerings.some(c=>c.pending)?[['Pending','Pending']]:[])]:
      page==='results'?[['','All courses'],['Published','Published'],['Registered','Awaiting publication']]:
      roster||event?[[ '',event?'All events':'All records'],...['Registered','Submitted','Returned','Published',...(event&&v.events.some(e=>e.state==='Dropped')?['Dropped']:[])].map(k=>[k,k])]:
      page==='classes'||page==='registrations'?[]:[['','All courses'],...v.offerings.map(c=>[c.offering||c.code,c.code+(c.sectionName?' · '+c.sectionName:'')])];
    const match=(x,t)=>!t||(key==='code'?x.key:x.record[key])===t;
    const rows=source.filter(x=>match(x,filter));
    const field=order.replace(/^-/,'');
    const direction=order.startsWith('-')?-1:1;
    if(event&&order==='oldest')rows.reverse();
    if(!event&&columns[page].includes(field)&&field!=='action')rows.sort((a,b)=>{
      const x=a.values[field],y=b.values[field];
      if(x==null||y==null)return Number(x==null)-Number(y==null);
      return direction*compare(x,y)||compare(a.code,b.code);
    });
    const start=Math.min(Math.max(0,offset),Math.max(0,Math.floor((rows.length-1)/limit)*limit));
    const cols=(columns[page]||[]).map(id=>({id,label:page==='classes'&&id==='seats'?'Enrolment':names[id]}));
    return {rows:rows.slice(start,start+limit),start,total:data.length,count:rows.length,cols,
      tabs:tabs.map(([value,label])=>({value,label,count:source.filter(x=>match(x,value)).length})),
      ready:role==='Instructor'?data.filter(x=>['Registered','Returned'].includes(x.record.state)).length:undefined};
  }
  // Whitelist the four request shapes in report §3.5.5. Keep UI state local.
  function action(actor,d){
    const {action,id,version}=d;
    if(action==='register')return {actor,action,code:d.code};
    if(action==='submit')return {actor,action,id,version,mark:d.mark};
    if(action==='return')return {actor,action,id,version,reason:d.reason.trim()};
    if(action==='publish')return {actor,action,id,version};
    throw new Error('Unknown academic action.');
  }
  return {read,labels,action};
})();
if(typeof module!=='undefined')module.exports=RecordSets;
