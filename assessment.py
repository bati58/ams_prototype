"""Assessment plans, immutable submissions and staged publication in My sample."""
from contextlib import closing
from fractions import Fraction
import json
import re
import sqlite3
import notices

from directory import check, HEAD
from registry import audit, now, one, rows, text

TABLES=('grading_policy','assessment_plan','submission','result_decision')
SCHEMA="""
CREATE TABLE grading_policy(version INTEGER PRIMARY KEY, bands TEXT NOT NULL, repeats TEXT NOT NULL,
    actor TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE assessment_plan(offering TEXT PRIMARY KEY REFERENCES offering, revision INTEGER NOT NULL,
    components TEXT NOT NULL, actor TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE submission(id TEXT REFERENCES enrolment, version INTEGER NOT NULL,
    scale INTEGER NOT NULL REFERENCES grading_policy, parts TEXT NOT NULL, total NUMERIC NOT NULL,
    grade TEXT NOT NULL, points NUMERIC NOT NULL, actor TEXT, submitted TEXT,
    amendment TEXT NOT NULL, legacy INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(id,version));
CREATE TABLE result_decision(id TEXT, version INTEGER, stage TEXT CHECK(stage IN ('Department','Registrar')),
    decision TEXT CHECK(decision IN ('Approved','Returned')), actor TEXT NOT NULL, decided TEXT NOT NULL,
    note TEXT NOT NULL, PRIMARY KEY(id,version,stage), FOREIGN KEY(id,version) REFERENCES submission);
"""
BANDS=[[90,'A+',4],[85,'A',4],[80,'A−',3.75],[75,'B+',3.5],[70,'B',3],
       [65,'B−',2.75],[60,'C+',2.5],[50,'C',2],[45,'C−',1.75],[40,'D',1],[0,'F',0]]
DEFAULT=[dict(name='Final mark',maximum=100,weight=100)]


def migrate(db):
    if db.execute('PRAGMA user_version').fetchone()[0] in (4,5):
        return
    db.execute('BEGIN IMMEDIATE')
    try:
        for stmt in SCHEMA.split(';'):
            if stmt.strip():
                db.execute(stmt)
        db.execute("INSERT INTO grading_policy VALUES(1,?,'all','System',?)",(json.dumps(BANDS),now()))
        # Earlier events stored transitions, not intermediate scores. Import only the surviving mark.
        original=policy(db)
        for r in rows(db,"SELECT * FROM enrolment WHERE state!='Registered'"):
            version=r['version'] if r['state']=='Submitted' else r['version']-1
            e=one(db,"SELECT * FROM event WHERE id=? AND version=? AND state='Submitted'",r['id'],version) or {}
            store_submission(db,r['id'],version,e.get('actor'),e.get('time'),original,
                             [dict(**DEFAULT[0],score=r['mark'])],r['mark'],'',True)
            if r['state']!='Submitted':
                decision=one(db,'SELECT * FROM event WHERE id=? AND version=?',r['id'],r['version'])
                status='Approved' if r['state']=='Published' else 'Returned'
                db.execute("INSERT INTO result_decision VALUES(?,?,'Registrar',?,?,?,?)",
                    (r['id'],version,status,decision['actor'],decision['time'],decision['reason']))
        db.execute('PRAGMA user_version=4')
        db.commit()
    except Exception:
        db.rollback()
        raise


def reset(db):
    db.execute('DELETE FROM result_decision')
    db.execute('DELETE FROM submission')


def policy(db,version=None):
    item=one(db,'SELECT * FROM grading_policy WHERE version=?',version) if version else one(
        db,'SELECT * FROM grading_policy ORDER BY version DESC LIMIT 1')
    item['bands']=json.loads(item['bands'])
    return item


def numeric(value,label,limit,positive=False):
    raw=str(value)
    check(re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,2})?',raw),400,
          label+' must be a number with at most two decimal places.')
    v=Fraction(raw)
    check((v>0 if positive else v>=0) and v<=Fraction(str(limit)),400,
          'Check '+label+'. The maximum is '+str(limit)+'.')
    return int(v) if v.denominator==1 else float(v)


def rounded(value):
    # Half up, once, using exact rationals until the displayed hundredth.
    hundredths=int(value*100+Fraction(1,2))
    return hundredths//100 if hundredths%100==0 else hundredths/100


def configure(db,actor,person,op,d):
    if op=='grading':
        check(person['role']=='Registrar',403,'Only a Registrar can change grading rules.')
        old=policy(db)
        check(type(d.get('version')) is int and d['version']==old['version'],409,'Reload the current grading policy.')
        bands=d.get('bands')
        repeat=d.get('repeats')
        check(repeat in ('all','latest','best'),400,'Choose a repeat rule.')
        check(isinstance(bands,list) and 2<=len(bands)<=20,400,'Use 2 to 20 grade bands.')
        parsed=[]
        for band in bands:
            check(isinstance(band,list) and len(band)==3,400,'Each band needs a minimum, letter and points.')
            minimum=numeric(band[0],'Minimum',100)
            letter=text(band[1],'a grade label',10)
            points=numeric(band[2],'Grade points',10)
            check(not parsed or (minimum<parsed[-1][0] and points<=parsed[-1][2]),400,
                  'List thresholds from highest to lowest with non-increasing points.')
            check(all(letter.casefold()!=b[1].casefold() for b in parsed),400,'Grade labels must be unique.')
            parsed.append([minimum,letter,points])
        check(parsed[-1][0]==0,400,'The last grade must start at zero.')
        db.execute('INSERT INTO grading_policy(bands,repeats,actor,created) VALUES(?,?,?,?)',
                   (json.dumps(parsed),repeat,actor,now()))
        audit(db,actor,'grading.changed',str(old['version']+1),old,policy(db))
        return
    check(person['role']=='Instructor',403,'Only the assigned instructor can set up components.')
    offering=d.get('offering')
    check(isinstance(offering,str) and one(db,"""SELECT 1 FROM offering o JOIN section s ON s.id=o.section
          JOIN academic_term t ON s.term=t.id JOIN course c ON o.code=c.code
          WHERE o.id=? AND o.instructor=? AND c.department=? AND t.active=1
          AND NOT EXISTS(SELECT 1 FROM draft_offering WHERE id=o.id)""",
          offering,actor,person['department']),403,'Choose an assigned offering in the current term.')
    old=plan(db,offering)
    check(not old['locked'],409,'Components are locked after the first submission.')
    check(type(d.get('revision')) is int and d['revision']==old['revision'],409,'Reload the latest components.')
    parts=d.get('components')
    check(isinstance(parts,list) and 1<=len(parts)<=12,400,'Choose 1 to 12 components.')
    parsed=[]
    for part in parts:
        check(isinstance(part,dict),400,'Check each component.')
        name=text(part.get('name'),'a component name',60)
        check(all(name.casefold()!=x['name'].casefold() for x in parsed),400,'Component names must be unique.')
        parsed.append(dict(name=name,maximum=numeric(part.get('maximum'),'Maximum',9999,True),
                           weight=numeric(part.get('weight'),'Weight',100,True)))
    check(sum(Fraction(str(x['weight'])) for x in parsed)==100,400,'Weights must total exactly 100%.')
    db.execute('INSERT OR REPLACE INTO assessment_plan VALUES(?,?,?,?,?)',
               (offering,old['revision']+1,json.dumps(parsed),actor,now()))
    audit(db,actor,'assessment.components',offering,old,plan(db,offering))


def plan(db,offering):
    spec=one(db,'SELECT revision,components FROM assessment_plan WHERE offering=?',offering)
    locked=bool(one(db,"SELECT 1 FROM enrolment WHERE offering=? AND state!='Registered'",offering))
    return dict(revision=spec['revision'] if spec else 0,
                components=json.loads(spec['components']) if spec else DEFAULT,locked=locked)


def calculate(components,values):
    check(isinstance(values,list) and len(values)==len(components),400,'Enter every component score once.')
    parts=[]
    total=Fraction()
    for c,v in zip(components,values):
        score=numeric(v,c['name'],c['maximum'])
        parts.append(dict(**c,score=score))
        total+=Fraction(str(score))*Fraction(str(c['weight']))/Fraction(str(c['maximum']))
    return parts,rounded(total)


def store_submission(db,rid,version,actor,submitted,scale,parts,total,amendment,legacy=False):
    _,grade,points=next(b for b in scale['bands'] if total>=b[0])
    db.execute('INSERT INTO submission VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (rid,version,scale['version'],json.dumps(parts),total,grade,points,actor,submitted,amendment,legacy))


def history(db,rid):
    result=rows(db,'SELECT * FROM submission WHERE id=? ORDER BY version DESC',rid)
    for item in result:
        item['parts']=json.loads(item['parts'])
        item['decisions']=rows(db,'SELECT * FROM result_decision WHERE id=? AND version=? ORDER BY stage',
                               rid,item['version'])
    return result


def record(db,rid):
    check(isinstance(rid,str),400,'Choose a registration.')
    item=one(db,"""SELECT e.*,o.instructor,c.department,o.code FROM active_enrolment e
            JOIN offering o ON o.id=e.offering JOIN course c ON c.code=o.code
            JOIN section s ON s.id=o.section JOIN academic_term t ON t.id=s.term
            WHERE e.id=? AND t.active=1""",rid)
    check(item,409,'Registration unavailable. Refresh records.')
    return item


def transition(db,r,state,mark,reason,actor):
    version=r['version']+1
    db.execute('UPDATE enrolment SET state=?,version=?,mark=?,reason=? WHERE id=?',
               (state,version,mark,reason,r['id']))
    db.execute('INSERT INTO event(id,actor,state,version,reason,time) VALUES(?,?,?,?,?,?)',
               (r['id'],actor,state,version,reason,now()))


def published(db,rid):
    return one(db,"""SELECT s.* FROM submission s JOIN result_decision d USING(id,version)
                       WHERE s.id=? AND d.stage='Registrar' AND d.decision='Approved'
                       ORDER BY s.version DESC LIMIT 1""",rid)


def submit(db,r,actor,op,d):
    released=published(db,r['id'])
    if op=='amend':
        check(r['state']=='Published' and released,409,'Only a published result can be amended.')
    else:
        check(r['state'] in ('Registered','Returned'),409,'Return the submission or request a published amendment.')
    amendment=''
    if released:
        reason=d.get('reason')
        check(isinstance(reason,str) and 1<=len(reason.strip())<=300,400,'Enter an amendment reason of 1 to 300 characters.')
        amendment=reason.strip()
    spec=plan(db,r['offering'])
    scale=policy(db,released['scale'] if released else None)
    if 'scores' in d:
        check('mark' not in d,400,'Supply component scores only.')
        check(type(d.get('revision')) is int and d['revision']==spec['revision'],409,'Assessment components changed.')
        check(type(d.get('scale')) is int and d['scale']==scale['version'],409,'The grading scale changed. Refresh records.')
        parts,total=calculate(spec['components'],d['scores'])
    else:
        check(not spec['revision'],400,'Enter individual component scores.')
        check(d.get('scale',scale['version'])==scale['version'],409,'Refresh the grading scale.')
        value=str(d.get('mark','')).strip()
        check(re.fullmatch(r'[0-9]{1,3}',value) and int(value)<=100,400,'Use a whole number from 0 to 100.')
        parts,total=calculate(DEFAULT,[value])
    check(not released or parts!=json.loads(released['parts']),400,'Change a score before requesting an amendment.')
    store_submission(db,r['id'],r['version']+1,actor,now(),scale,parts,total,amendment)
    transition(db,r,'Submitted',total,amendment,actor)


def decide(db,r,actor,stage,decision,note):
    check(r['state']=='Submitted',409,'Only a current submission can be reviewed.')
    v=r['version']
    item=one(db,'SELECT * FROM submission WHERE id=? AND version=?',r['id'],v)
    check(item and item['total']==r['mark'],409,'Refresh the current submission.')
    check(actor not in (r['student'],item['actor']),403,'A reviewer cannot decide their own work.')
    previous=one(db,"SELECT * FROM result_decision WHERE id=? AND version=? AND stage='Department'",r['id'],v)
    if stage=='Department':
        check(not previous,409,'This version already has a departmental decision.')
    elif decision=='Approved':
        check(previous and previous['decision']=='Approved',409,'Department approval is required for this version.')
        check(previous['actor']!=actor,403,'A different reviewer must give final approval.')
    if decision=='Returned' or stage=='Department':
        check(isinstance(note,str) and note.strip() and len(note.strip().encode('utf-16-le'))//2<=300,
              400,'Enter a review note of 1 to 300 characters.')
        note=note.strip()
    db.execute('INSERT INTO result_decision VALUES(?,?,?,?,?,?,?)',
               (r['id'],v,stage,decision,actor,now(),note))
    if decision=='Returned':
        transition(db,r,'Returned',r['mark'],note,actor)
    elif stage=='Registrar':
        transition(db,r,'Published',r['mark'],'',actor)


def update(db,actor,person,op,d):
    if op in ('components','grading'):
        return configure(db,actor,person,op,d)
    check(op in ('submit','amend','publish','return'),400,'Unknown academic operation.')
    entering=op in ('submit','amend')
    check(person['role']==('Instructor' if entering else 'Registrar'),403,'Action outside your role.')
    r=record(db,d.get('id'))
    if entering:
        check(r['instructor']==actor and r['department']==person['department'],403,'Class outside your assignment.')
    check(type(d.get('version')) is int and d['version']==r['version'],409,
          'This record changed. Review version '+str(r['version'])+'.')
    if entering:
        submit(db,r,actor,op,d)
    elif op=='return':
        decide(db,r,actor,'Registrar','Returned',d.get('reason'))
    else:
        decide(db,r,actor,'Registrar','Approved','Approved and released')


def department_decision(folder,actor,people,msg):
    p=people[actor]
    check(p['role']==HEAD and p.get('active',True),403,'Department access required.')
    check(msg.get('department',p['department'])==p['department'],403,'Outside your department.')
    check(msg.get('decision') in ('Approved','Returned'),400,'Choose a decision.')
    with closing(sqlite3.connect(folder/'sample.sqlite3',timeout=10)) as db,db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        check(msg.get('series')==db.execute('SELECT series FROM meta').fetchone()[0],409,'The sample was reset.')
        r=record(db,msg.get('id'))
        check(r['department']==p['department'],403,'Outside your department.')
        check(type(msg.get('version')) is int and r['version']==msg['version'],409,'Review the latest submission.')
        decide(db,r,actor,'Department',msg['decision'],msg.get('reason'))
        notices.result(db,people,record(db,r['id']),'approved' if msg['decision']=='Approved' else 'return')
        db.execute('UPDATE meta SET revision=lower(hex(randomblob(16)))')


def department_queue(db,dept,people):
    queue=rows(db,"""SELECT e.id,e.student,e.version,e.offering,o.code,c.title,s.name AS section
           FROM active_enrolment e JOIN offering o ON o.id=e.offering JOIN course c ON o.code=c.code
           JOIN section s ON s.id=o.section JOIN academic_term t ON t.id=s.term
           WHERE t.active=1 AND c.department=? AND e.state='Submitted' ORDER BY e.id""",dept)
    for item in queue:
        item['name']=people.get(item['student'],{}).get('name',item['student'])
        item['submission']=history(db,item['id'])[0]
        previous=published(db,item['id'])
        if previous:
            item['previous']=previous['total']
    return queue


# A pending amendment must never replace an earlier release in any projection.
RELEASES="""WITH releases AS (
             SELECT id,max(version) AS version FROM result_decision
             WHERE stage='Registrar' AND decision='Approved' GROUP BY id)
          """


def results(db,sid=None):
    sql=RELEASES+"""SELECT e.id,e.student,su.total AS mark,su.grade,su.points,su.scale,su.parts,su.legacy,
                 o.code,c.title,c.credits,t.name AS term,t.id AS termId,s.name AS section
          FROM releases JOIN submission su USING(id,version)
          JOIN active_enrolment e ON e.id=su.id JOIN offering o ON e.offering=o.id
          JOIN course c ON o.code=c.code JOIN section s ON s.id=o.section
          JOIN academic_term t ON s.term=t.id LEFT JOIN term_dates td ON td.id=t.id
          WHERE (? IS NULL OR e.student=?) ORDER BY td.start,t.rowid,e.id"""
    out=rows(db,sql,sid,sid)
    for item in out:
        item['parts']=json.loads(item['parts'])
    return out


def average(items):
    credits=sum(x['credits'] for x in items)
    quality=sum(x['credits']*Fraction(str(x['points'])) for x in items)
    return dict(credits=credits,quality=rounded(quality),gpa=rounded(quality/credits) if credits else None)


def gpa(attempts,repeat):
    terms={}
    for item in attempts:
        terms.setdefault(item['termId'],[]).append(item)
    selected={}
    semesters=[]
    for term,items in terms.items():
        for item in items:
            key=item['id'] if repeat=='all' else item['code']
            if repeat!='best' or key not in selected or item['points']>=selected[key]['points']:
                selected[key]=item
        semesters.append(dict(id=term,name=items[0]['term'],**average(items),cumulative=average(selected.values())))
    return dict(semesters=semesters,cumulative=average(selected.values()),
                included=[item['id'] for item in selected.values()])


def enrich(db,view,role):
    current=policy(db)
    assessment=dict(policy=current)
    view['assessment']=assessment
    if role=='Student':
        sid=view['actor']
        released=view['registry']['results']
        assessment['gpa']=gpa(released,current['repeats'])
        by_id={r['id']:r for r in released}
        for item in view['rows']:
            if item['id'] in by_id:
                result=by_id[item['id']]
                item.update(state='Published',mark=result['mark'],grade=result['grade'],points=result['points'])
        return
    if role=='Registrar':
        assessment['policies']=[policy(db,v[0]) for v in db.execute('SELECT version FROM grading_policy ORDER BY version DESC')]
        by_student={}
        for item in view['registry']['results']:
            by_student.setdefault(item['student'],[]).append(item)
        assessment['gpas']={sid:gpa(items,current['repeats']) for sid,items in by_student.items()}
    else:
        for course in view['offerings']:
            course['plan']=plan(db,course['offering'])
    for r in view['rows']:
        r['submissions']=history(db,r['id'])
        pending=r['state']=='Submitted'
        r['departmentApproved']=pending and any(x['stage']=='Department' and x['decision']=='Approved'
            for x in r['submissions'][0]['decisions'])
        released=published(db,r['id'])
        if released:
            r['released']=dict(total=released['total'],grade=released['grade'],scale=released['scale'])
            if role=='Instructor' and released['scale']!=current['version']:
                r['originalPolicy']=policy(db,released['scale'])
