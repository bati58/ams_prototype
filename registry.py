"""Registrar catalogue and student records for the authenticated sample."""
import csv
import json
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone

from directory import check, Invalid

TABLES = ('programme','term_dates','draft_offering','student_record','correction','registry_event','import_result')
SCHEMA = """
CREATE TABLE programme(id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL REFERENCES department);
ALTER TABLE course ADD COLUMN credits INTEGER NOT NULL DEFAULT 3 CHECK(credits>0);
ALTER TABLE course ADD COLUMN programme TEXT REFERENCES programme;
CREATE TABLE term_dates(id TEXT PRIMARY KEY REFERENCES academic_term, year TEXT NOT NULL,
    start TEXT NOT NULL, end TEXT NOT NULL, opens TEXT NOT NULL, closes TEXT NOT NULL);
CREATE TABLE draft_offering(id TEXT PRIMARY KEY REFERENCES offering);
CREATE TABLE student_record(id TEXT PRIMARY KEY REFERENCES person, name TEXT NOT NULL,
    programme TEXT NOT NULL REFERENCES programme, year INTEGER NOT NULL CHECK(year>0),
    status TEXT NOT NULL, phone TEXT NOT NULL);
CREATE TABLE correction(id INTEGER PRIMARY KEY, student TEXT NOT NULL REFERENCES person, field TEXT NOT NULL,
    original TEXT NOT NULL, proposed TEXT NOT NULL, reason TEXT NOT NULL, submitted TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending', reviewer TEXT, response TEXT, reviewed TEXT);
CREATE UNIQUE INDEX one_request ON correction(student,field) WHERE status='Pending';
CREATE TABLE registry_event(seq INTEGER PRIMARY KEY, time TEXT NOT NULL, actor TEXT NOT NULL,
    action TEXT NOT NULL, target TEXT NOT NULL, before TEXT, after TEXT);
CREATE TABLE import_result(request TEXT PRIMARY KEY REFERENCES receipt(request) DEFERRABLE INITIALLY DEFERRED,
    result TEXT NOT NULL);
"""


def migrate(db):
    if db.execute('PRAGMA user_version').fetchone()[0] in (2,3,4,5):
        return
    db.execute('BEGIN IMMEDIATE')
    try:
        for statement in SCHEMA.split(';'):
            if statement.strip():
                db.execute(statement)
        db.execute("INSERT INTO programme SELECT id,name,id FROM department")
        db.execute("UPDATE course SET programme=department")
        db.execute("PRAGMA user_version=2")
        db.commit()
    except Exception:
        db.rollback()
        raise


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def today():
    return datetime.now(timezone(timedelta(hours=3))).date().isoformat()


def text(value, label, limit=100):
    check(isinstance(value,str) and 0<len(value.strip())<=limit and value.strip().isprintable(),
          400,f'Enter {label} (1–{limit} characters).')
    return value.strip()


def code(value):
    key=text(value,'a code',24).upper()
    check(re.fullmatch(r'[A-Z][A-Z0-9_-]{0,23}',key),400,'Start codes with a letter. Use letters, digits, underscores or hyphens.')
    return key


def number(value, label, high):
    check(re.fullmatch(r'[0-9]{1,5}',str(value)) and 1<=int(value)<=high,
          400,f'{label} must be a whole number from 1 to {high}.')
    return int(value)


def one(db,sql,*params):
    row=db.execute(sql,params).fetchone()
    return dict(row) if row else None


def rows(db,sql,*params):
    return [dict(r) for r in db.execute(sql,params)]


def audit(db,actor,action,target,before,after):
    db.execute('INSERT INTO registry_event(time,actor,action,target,before,after) VALUES(?,?,?,?,?,?)',
               (now(),actor,action,target,json.dumps(before),json.dumps(after)))


def revision(db):
    return db.execute('SELECT coalesce(max(seq),0) FROM registry_event').fetchone()[0]


TERM = """SELECT t.*,d.year,d.start,d.end,d.opens,d.closes FROM academic_term t
          LEFT JOIN term_dates d ON d.id=t.id"""
OFFER = """SELECT o.*,d.id IS NULL AS published,
           (SELECT count(*) FROM active_enrolment e WHERE e.offering=o.id) AS enrolled,
           (SELECT count(plan) FROM places e WHERE e.offering=o.id) AS reserved
           FROM offering o LEFT JOIN draft_offering d ON d.id=o.id"""
QUERIES = {
    'department': 'SELECT * FROM department',
    'programme': 'SELECT * FROM programme',
    'course': 'SELECT code AS id,title AS name,department,programme,credits,prerequisite FROM course',
    'term': TERM,
    'section': 'SELECT * FROM section',
    'offering': OFFER
}
STATUSES=('Active','On leave','Suspended','Withdrawn','Graduated')
FIELDS=('name','programme','year','status','phone')
CSV_FIELDS=('id',*FIELDS)


def student(db,people,sid):
    saved=one(db,'SELECT * FROM student_record WHERE id=?',sid)
    if saved:
        return saved
    p=people.get(sid)
    if p and p['role']=='Student':
        return dict(id=sid,name=p['name'],programme=p['department'] if one(db,'SELECT id FROM programme WHERE id=?',
                    p['department']) else '',year=1,status='Active',phone='')


def snapshot(db,actor,people,request=None):
    reg=people[actor]['role']=='Registrar'
    data=dict(statuses=STATUSES,programme=rows(db,QUERIES['programme']+' ORDER BY name'))
    if reg:
        data.update({k:rows(db,q+' ORDER BY 1') for k,q in QUERIES.items() if k!='programme'})
        data.update(instructors=[dict(id=k,name=v['name'],department=v['department']) for k,v in people.items()
                                 if v['role']=='Instructor' and v.get('active',True)],today=today())
        ids={k for k,v in people.items() if v['role']=='Student'}
        ids.update(r[0] for r in db.execute('SELECT id FROM student_record'))
        data['students']=[dict(student(db,people,k),linked=people.get(k,{}).get('role')=='Student') for k in sorted(ids)]
        if request:
            result=one(db,'SELECT result FROM import_result WHERE request=?',request)
            if result:
                data['imported']=json.loads(result['result'])
    else:
        data['students']=[student(db,people,actor)]
    data['corrections']=rows(db,'SELECT * FROM correction '+('' if reg else 'WHERE student=? ')+
                             'ORDER BY id DESC',*(() if reg else (actor,)))
    from assessment import results
    data['results']=results(db,None if reg else actor)
    if reg:
        data['changes']=rows(db,'SELECT * FROM registry_event ORDER BY seq DESC')
        for event in data['changes']:
            for k in ('before','after'):
                event[k]=json.loads(event[k])
        data['version']=revision(db)
    return data


def require(db,kind,key):
    row=one(db,'SELECT * FROM ('+QUERIES[kind]+') WHERE id=?',code(key))
    check(row,400,'Choose a valid '+kind+'.')
    return row


def save_structure(db,actor,kind,d,people):
    key=code(d.get('id'))
    old=one(db,'SELECT * FROM ('+QUERIES[kind]+') WHERE id=?',key)
    check(d.get('edit') is bool(old),409,'Code already exists or record changed. Refresh and review the list.')
    name=text(d.get('name'),'a name') if kind!='offering' else None
    if kind=='department':
        db.execute('INSERT INTO department VALUES(?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name',(key,name))
    if kind=='programme':
        dept=require(db,'department',d.get('department'))['id']
        check(not old or old['department']==dept,409,'A programme belongs to its original department.')
        db.execute('INSERT INTO programme VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name',(key,name,dept))
    if kind=='course':
        prog=require(db,'programme',d.get('programme'))
        credits=number(d.get('credits'),'Credits',60)
        prereq=code(d['prerequisite']) if d.get('prerequisite') else None
        seen={key}
        current=prereq
        while current:
            check(current not in seen,400,'Prerequisites cannot form a cycle.')
            seen.add(current)
            current=require(db,'course',current)['prerequisite']
        if old:
            check(not one(db,'SELECT 1 FROM places e JOIN offering o ON o.id=e.offering WHERE o.code=?',key),
                  409,'This course has registrations. Create a new code to preserve existing records.')
            check(prog['department']==old['department'] or not one(db,'SELECT 1 FROM offering WHERE code=?',key),
                  409,'An offered course must stay in its department.')
        db.execute("""INSERT INTO course(code,title,department,programme,credits,prerequisite,icon,tone)
                      VALUES(?,?,?,?,?,?,'BookOpen','blue') ON CONFLICT(code) DO UPDATE SET
                      title=excluded.title,department=excluded.department,programme=excluded.programme,
                      credits=excluded.credits,prerequisite=excluded.prerequisite""",
                   (key,name,prog['department'],prog['id'],credits,prereq))
    if kind=='term':
        year=text(d.get('year'),'an academic year',20)
        try:
            dates=[date.fromisoformat(str(d.get(k))).isoformat() for k in ('start','end','opens','closes')]
        except ValueError:
            raise Invalid(400,'Choose all four term and registration dates.')
        start,end,opens,closes=dates
        check(start<=end and opens<=closes<=end,400,'Check the date order. Registration must close by the term end.')
        if old and one(db,'SELECT 1 FROM section s JOIN offering o ON o.section=s.id JOIN places e ON e.offering=o.id WHERE s.term=?',key):
            check(old['name']==name and (not old['year'] or (year,start,end)==(old['year'],old['start'],old['end'])),
                  409,'Only the registration window can change after enrolment.')
        db.execute('INSERT INTO academic_term VALUES(?,?,0) ON CONFLICT(id) DO UPDATE SET name=excluded.name',(key,name))
        db.execute('INSERT OR REPLACE INTO term_dates VALUES(?,?,?,?,?,?)',(key,year,*dates))
    if kind=='section':
        term=require(db,'term',d.get('term'))['id']
        check(not old or old['term']==term,409,'Sections stay in the original term.')
        check(not old or not one(db,'SELECT 1 FROM offering o JOIN places e ON e.offering=o.id WHERE o.section=?',key),
              409,'Sections with registrations are locked.')
        db.execute('INSERT INTO section VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name',(key,term,name))
    if kind=='offering':
        c=require(db,'course',d.get('code'))
        section=require(db,'section',d.get('section'))
        tutor=code(d.get('instructor'))
        p=people.get(tutor,{})
        check(p.get('role')=='Instructor' and p.get('department')==c['department'] and p.get('active',True),
              400,'Choose an active instructor in the course department.')
        capacity=number(d.get('capacity'),'Capacity',9999)
        check(type(d.get('published')) is bool,400,'Choose draft or published.')
        if old:
            check((c['id'],section['id'])==(old['code'],old['section']),409,'Create a separate offering for a new course or section.')
            occupied=old['enrolled']+old['reserved']
            check(not occupied or (d['published'] and capacity>=occupied),409,
                  'Keep this offering published with space for confirmed and pending registrations.')
            check(tutor==old['instructor'] or not one(db,"SELECT 1 FROM enrolment WHERE offering=? AND state!='Registered'",key),
                  409,'Instructor assignment is locked after assessment starts.')
        db.execute("""INSERT INTO offering VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                      capacity=excluded.capacity,instructor=excluded.instructor""",(key,c['id'],section['id'],tutor,capacity))
        db.execute('DELETE FROM draft_offering WHERE id=?',(key,))
        if not d['published']:
            db.execute('INSERT INTO draft_offering VALUES(?)',(key,))
    audit(db,actor,kind+'.'+('updated' if old else 'created'),key,old,require(db,kind,key))


def validate_student(db,d,people):
    sid=code(d.get('id'))
    check(re.fullmatch('[A-Z][A-Z0-9]{2,19}',sid),400,'Student ID needs 3–20 letters or digits.')
    check(sid not in people or people[sid]['role']=='Student',400,'ID belongs to a non-student account.')
    name=text(d.get('name'),'a student name',80)
    check(any(c.isalpha() for c in name) and all(c.isalpha() or c in " .'-" for c in name),400,'Check the student name.')
    programme=require(db,'programme',d.get('programme'))['id']
    year=number(d.get('year'),'Year',12)
    status=text(d.get('status'),'a status',20)
    check(status in STATUSES,400,'Choose a listed student status.')
    phone=d.get('phone','')
    check(isinstance(phone,str) and (not phone or re.fullmatch(r'\+?[0-9 ()-]{5,24}',phone) and
          sum(c.isdigit() for c in phone)>=5),400,'Check the phone number.')
    return dict(id=sid,name=name,programme=programme,year=year,status=status,phone=phone)


def write_student(db,actor,old,new,action):
    db.execute('INSERT OR IGNORE INTO person VALUES(?)',(new['id'],))
    db.execute("""INSERT INTO student_record VALUES(:id,:name,:programme,:year,:status,:phone)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name,programme=excluded.programme,
               year=excluded.year,status=excluded.status,phone=excluded.phone""",new)
    audit(db,actor,action,new['id'],old,new)


def import_students(db,actor,d,people,request):
    raw=d.get('csv')
    check(isinstance(raw,str) and len(raw.encode())<=48000,400,'Choose a UTF-8 CSV under 48 KB.')
    # All six fields are single-line. Parse each physical row independently so
    # one missing quote cannot consume the rest of a valid class list.
    lines=raw.lstrip('\ufeff').splitlines()
    header=next(csv.reader(lines[:1],strict=True),None)
    check(header==list(CSV_FIELDS),400,'Use the exact header '+','.join(CSV_FIELDS)+'.')
    seen=set()
    result={'accepted':0,'errors':[]}
    for line,raw_row in enumerate(lines[1:],2):
        if not raw_row.strip():
            continue
        try:
            values=next(csv.reader([raw_row],strict=True))
            check(len(values)==len(CSV_FIELDS),400,'Expected six columns.')
            new=validate_student(db,dict(zip(CSV_FIELDS,(v.strip() for v in values))),people)
            sid=new['id']
            check(sid not in seen,400,'Duplicate ID in file.')
            seen.add(sid)
            old=student(db,people,sid)
            check(not one(db,'SELECT 1 FROM student_record WHERE id=?',sid),400,'Record already exists. Use Edit.')
            write_student(db,actor,old,new,'student.imported')
            result['accepted']+=1
        except csv.Error:
            result['errors'].append(dict(row=line,message='Check CSV quotes. Use one line per student.'))
        except Invalid as exc:
            result['errors'].append(dict(row=line,message=str(exc)))
    check(seen or result['errors'],400,'Add a student row below the header.')
    db.execute('INSERT INTO import_result VALUES(?,?)',(request,json.dumps(result)))


def correction(db,actor,d,people,review):
    if not review:
        field=d.get('field')
        check(field in FIELDS,400,'Choose a field to correct.')
        old=student(db,people,actor)
        proposed=validate_student(db,{**old,field:d.get('proposed')},people)[field]
        check(proposed!=old[field],400,'Enter a different value.')
        check(not one(db,"SELECT id FROM correction WHERE student=? AND field=? AND status='Pending'",actor,field),
              409,'A request for this field is already pending.')
        cursor=db.execute("""INSERT INTO correction(student,field,original,proposed,reason,submitted)
                          VALUES(?,?,?,?,?,?)""",(actor,field,str(old[field]),str(proposed),text(d.get('reason'),'a reason',500),now()))
        sid,cid=actor,cursor.lastrowid
        before=None
    else:
        cid=number(d.get('id'),'Request number',99999)
        before=one(db,'SELECT * FROM correction WHERE id=?',cid)
        check(before and before['status']=='Pending',409,'This request was already reviewed or is unavailable.')
        sid,field=before['student'],before['field']
        status=d.get('decision')
        check(status in ('Approved','Rejected'),400,'Choose a decision.')
        if status=='Approved':
            old=student(db,people,sid)
            check(old and str(old[field])==before['original'],409,'The field changed. Review the record before rejecting this outdated request.')
            new=validate_student(db,{**old,field:before['proposed']},people)
            write_student(db,actor,old,new,'student.corrected')
        db.execute('UPDATE correction SET status=?,reviewer=?,response=?,reviewed=? WHERE id=?',
                   (status,actor,text(d.get('response'),'a decision note',500),now(),cid))
    audit(db,actor,'correction.reviewed' if review else 'correction.requested',sid,before,
          one(db,'SELECT * FROM correction WHERE id=?',cid))
    import notices
    if review:
        notices.send(db,people,[sid],f'correction/{cid}/review','Decision','Correction '+status.lower(),
                     f'The Registrar reviewed request #{cid}. Open your academic record for the response.')
    else:
        notices.send(db,people,notices.recipients(people,'Registrar'),f'correction/{cid}/request','Review',
                     'New correction request',f'Request #{cid} is ready for review in Corrections.')


def update(db,actor,op,d,people,request):
    try:
        import registration
        if op in ('add','cancelPlan','drop'):
            return registration.change(db,actor,people,op,d)
        if op=='request':
            check(people[actor]['role']=='Student' and d.get('id',actor)==actor,403,'Submit only your own correction.')
            return correction(db,actor,d,people,False)
        check(people[actor]['role']=='Registrar',403,'Registrar access required.')
        check(type(d.get('revision')) is int and d['revision']==revision(db),409,
              'Academic records changed. Refresh and review the latest values.')
        if op in QUERIES:
            save_structure(db,actor,op,d,people)
            if op=='offering':
                term=require(db,'section',d['section'])['term']
                registration.validate_timetable(db,term)
            if op=='term':
                term=require(db,'term',d['id'])
                deadline=registration.rules(db,term['id'])['deadline']
                check(not deadline or term['opens']<=deadline<=term['end'],409,
                      'Update the add/drop deadline before changing these dates.')
        elif op in ('room','lesson','removeLesson','policy','clearance','priorPass'):
            registration.save_schedule(db,actor,op,d,people)
        elif op=='activate':
            target=require(db,'term',d.get('id'))
            old=one(db,'SELECT id FROM academic_term WHERE active=1')
            check(not target['active'],409,'This term is already active.')
            db.execute('UPDATE academic_term SET active=0 WHERE active=1')
            db.execute('UPDATE academic_term SET active=1 WHERE id=?',(target['id'],))
            audit(db,actor,'term.activated',target['id'],old,{'id':target['id']})
        elif op=='student':
            new=validate_student(db,d,people)
            old=student(db,people,new['id'])
            check(d.get('edit') is bool(old),409,'Student ID exists or record changed. Check Student records.')
            check(new!=old,400,'No changes to save.')
            write_student(db,actor,old,new,'student.updated' if old else 'student.created')
        elif op=='import':
            import_students(db,actor,d,people,request)
        elif op=='review':
            correction(db,actor,d,people,True)
        else:
            raise Invalid(400,'Unknown academic record operation.')
    except sqlite3.IntegrityError as exc:
        raise Invalid(409,'This section name or course and section combination is already in use.') from exc
    except csv.Error as exc:
        raise Invalid(400,'Invalid CSV header. No rows were saved.') from exc
