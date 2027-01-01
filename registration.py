"""Term schedules, seat reservations and registration decisions for My sample."""
from contextlib import closing
from datetime import date
import re
import sqlite3

import registry
import notices
from directory import check, HEAD
from registry import one, rows, now, text, code, number, require, audit

TABLES=('room','lesson','term_rule','clearance','registration_plan','plan_item','plan_decision','withdrawn')
SCHEMA="""
CREATE TABLE room(id TEXT PRIMARY KEY, name TEXT NOT NULL, capacity INTEGER NOT NULL CHECK(capacity>0));
CREATE TABLE lesson(id INTEGER PRIMARY KEY, offering TEXT NOT NULL REFERENCES offering,
    room TEXT NOT NULL REFERENCES room, day INTEGER NOT NULL CHECK(day BETWEEN 1 AND 7),
    start TEXT NOT NULL, end TEXT NOT NULL, CHECK(start<end));
CREATE INDEX class_times ON lesson(offering,day);
CREATE TABLE term_rule(term TEXT PRIMARY KEY REFERENCES academic_term, minimum INTEGER NOT NULL,
    maximum INTEGER, restrict_programme INTEGER NOT NULL, clearance INTEGER NOT NULL,
    approval INTEGER NOT NULL, deadline TEXT);
CREATE TABLE clearance(term TEXT REFERENCES academic_term, student TEXT REFERENCES person,
    cleared INTEGER NOT NULL, PRIMARY KEY(term,student));
CREATE TABLE registration_plan(id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL REFERENCES person,
    term TEXT NOT NULL REFERENCES academic_term, submitted TEXT NOT NULL, status TEXT NOT NULL
    CHECK(status IN ('Pending','Approved','Rejected','Cancelled','Dropped')));
CREATE TABLE plan_item(plan INTEGER REFERENCES registration_plan, offering TEXT REFERENCES offering,
    PRIMARY KEY(plan,offering));
CREATE INDEX reserved_offerings ON plan_item(offering);
CREATE TABLE plan_decision(plan INTEGER REFERENCES registration_plan, department TEXT REFERENCES department,
    reviewer TEXT, decision TEXT, reason TEXT, reviewed TEXT, PRIMARY KEY(plan,department));
CREATE TABLE withdrawn(id TEXT PRIMARY KEY REFERENCES enrolment);
CREATE VIEW active_enrolment AS SELECT * FROM enrolment WHERE id NOT IN (SELECT id FROM withdrawn);
CREATE VIEW places AS
    SELECT student,offering,NULL AS plan FROM active_enrolment UNION ALL
    SELECT p.student,i.offering,p.id FROM registration_plan p JOIN plan_item i ON i.plan=p.id WHERE p.status='Pending';
"""


def migrate(db):
    if db.execute('PRAGMA user_version').fetchone()[0] in (3,4,5):
        return
    db.execute('BEGIN IMMEDIATE')
    try:
        for stmt in SCHEMA.split(';'):
            if stmt.strip():
                db.execute(stmt)
        db.execute('PRAGMA user_version=3')
        db.commit()
    except Exception:
        db.rollback()
        raise


def reset(db):
    for name in ('withdrawn','plan_decision','plan_item','registration_plan'):
        db.execute('DELETE FROM '+name)


def current(db):
    return db.execute('SELECT id FROM academic_term WHERE active=1').fetchone()[0]


def rules(db,term):
    return one(db,'SELECT * FROM term_rule WHERE term=?',term) or dict(
        term=term,minimum=0,maximum=None,restrict_programme=0,clearance=0,approval=0,deadline=None)


def eligible_student(db,people,sid):
    account=people.get(sid,{})
    check(account.get('role')=='Student' and account.get('active',True),409,'Student account is unavailable.')
    return registry.student(db,people,sid)


def timetable(db,term):
    return rows(db,"""SELECT l.*,o.code,o.instructor,c.title,c.department,s.name AS section,
                 r.name AS location FROM lesson l JOIN offering o ON l.offering=o.id
                 JOIN section s ON o.section=s.id JOIN room r ON r.id=l.room
                 JOIN course c ON c.code=o.code WHERE s.term=? ORDER BY l.day,l.start,l.room""",term)


def validate_timetable(db,term):
    # Revalidate after a session, room, capacity or instructor changes.
    check(not one(db,"""SELECT 1 FROM lesson l JOIN room r ON r.id=l.room JOIN offering o ON o.id=l.offering
                         WHERE o.capacity>r.capacity"""),409,'The room is smaller than the offering capacity.')
    lessons=timetable(db,term)
    for i,a in enumerate(lessons):
        for b in lessons[i+1:]:
            if b['day']!=a['day'] or b['start']>=a['end']:
                break
            check(a['room']!=b['room'],409,'Room conflict with '+a['code']+' in '+a['room']+'.')
            check(a['instructor']!=b['instructor'],409,'Instructor conflict with '+a['code']+'.')
            check(not one(db,"""SELECT 1 FROM places a JOIN places b ON a.student=b.student
                                 WHERE a.offering=? AND b.offering=?""",a['offering'],b['offering']),
                  409,'This creates a clash for a registered student or a reserved seat.')


def save_schedule(db,actor,op,d,people):
    term=current(db)
    check(d.get('term')==term,409,'The active term changed. Refresh before saving.')
    if op=='room':
        key=code(d.get('id'))
        old=one(db,'SELECT * FROM room WHERE id=?',key)
        check(d.get('edit') is bool(old),409,'That room code already exists or has changed.')
        db.execute("""INSERT INTO room VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET
                      name=excluded.name,capacity=excluded.capacity""",
                   (key,text(d.get('name'),'a room name'),number(d.get('capacity'),'Room capacity',9999)))
        new=one(db,'SELECT * FROM room WHERE id=?',key)
        validate_timetable(db,term)
    elif op in ('lesson','removeLesson'):
        old=None
        if 'id' in d or op=='removeLesson':
            key=number(d.get('id'),'Session ID',99999)
            old=one(db,'SELECT * FROM lesson WHERE id=?',key)
            check(old and old['offering']==d.get('offering'),409,'Session is unavailable.')
        o=require(db,'offering',d.get('offering'))
        check(require(db,'section',o['section'])['term']==term,409,'Choose an offering in the active term.')
        if op=='removeLesson':
            db.execute('DELETE FROM lesson WHERE id=?',(key,))
            new={'removed':True}
        else:
            tutor=people.get(o['instructor'],{})
            check(tutor.get('role')=='Instructor' and tutor.get('active',True) and
                  tutor.get('department')==require(db,'course',o['code'])['department'],409,
                  'Assign an active instructor in Academic setup first.')
            room=code(d.get('room'))
            check(one(db,'SELECT 1 FROM room WHERE id=?',room),400,'Choose a room.')
            start,end=(d.get(k) for k in ('start','end'))
            check(all(isinstance(v,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',v) for v in (start,end))
                  and start<end,400,'Enter a start time before the end time.')
            args=(room,number(d.get('day'),'Day',7),start,end)
            if old:
                db.execute('UPDATE lesson SET room=?,day=?,start=?,end=? WHERE id=?',(*args,key))
            else:
                key=db.execute('INSERT INTO lesson(offering,room,day,start,end) VALUES(?,?,?,?,?)',(o['id'],*args)).lastrowid
            new=one(db,'SELECT * FROM lesson WHERE id=?',key)
            validate_timetable(db,term)
    elif op=='policy':
        key=term
        old=rules(db,term)
        minimum=0 if str(d.get('minimum'))=='0' else number(d.get('minimum'),'Minimum credits',999)
        maximum=number(d.get('maximum'),'Maximum credits',999) if d.get('maximum') not in (None,'') else None
        check(maximum is None or maximum>=minimum,400,'The maximum must cover the minimum credits.')
        flags=[d.get(k) for k in ('restrict_programme','clearance','approval')]
        check(all(type(v) is bool for v in flags),400,'Choose each registration rule.')
        deadline=d.get('deadline') or None
        if deadline:
            try:
                deadline=date.fromisoformat(str(deadline)).isoformat()
            except ValueError:
                check(False,400,'Check the add/drop deadline.')
            dates=require(db,'term',term)
            check(not dates['opens'] or dates['opens']<=deadline<=dates['end'],400,
                  'Choose a deadline between registration opening and term end.')
        db.execute('INSERT OR REPLACE INTO term_rule VALUES(?,?,?,?,?,?,?)',(term,minimum,maximum,*flags,deadline))
        new=rules(db,term)
    else:
        key=code(d.get('student'))
        check(people.get(key,{}).get('role')=='Student',400,'Choose a student with an account.')
        db.execute('INSERT OR IGNORE INTO person VALUES(?)',(key,))
        old=standing(db,key,term)
        if op=='clearance':
            check(type(d.get('cleared')) is bool,400,'Choose clearance status.')
            db.execute('INSERT OR REPLACE INTO clearance VALUES(?,?,?)',(term,key,d['cleared']))
        else:
            course=require(db,'course',d.get('course'))['id']
            check(type(d.get('passed')) is bool,400,'Choose prior pass status.')
            if d['passed']:
                db.execute('INSERT OR IGNORE INTO prior_pass VALUES(?,?)',(key,course))
            else:
                db.execute('DELETE FROM prior_pass WHERE student=? AND code=?',(key,course))
        new=standing(db,key,term)
    audit(db,actor,'schedule.'+op,str(key),old,new)


def standing(db,sid,term):
    return dict(term=term,cleared=bool(one(db,'SELECT 1 FROM clearance WHERE student=? AND term=? AND cleared=1',
                sid,term)),passes=[x[0] for x in db.execute('SELECT code FROM prior_pass WHERE student=? ORDER BY code',(sid,))])


def occupied(db,sid,term,exclude=None):
    return rows(db,"""SELECT p.offering,o.code,c.credits,p.plan FROM places p JOIN offering o ON p.offering=o.id
        JOIN section s ON o.section=s.id JOIN course c ON c.code=o.code
        WHERE p.student=? AND s.term=? AND (? IS NULL OR p.plan IS NOT ?)""",
        sid,term,exclude,exclude)


def conflict(db,first,second):
    return one(db,"""SELECT 1 FROM lesson a JOIN lesson b ON a.day=b.day AND a.start<b.end AND b.start<a.end
                    WHERE a.offering=? AND b.offering=?""",first,second)


def review_departments(people):
    return {p['department'] for p in people.values() if p['role']==HEAD and p.get('active',True)}


def check_add(db,student,policy,existing,course,reviewers,decision=False):
    sid=student['id']
    check(student['status']=='Active',409,'An active student record is required.')
    check(not any(x['code']==course['code'] for x in existing),409,'You already have a registration or reservation for this course.')
    if not decision:
        check(not course['opens'] or course['opens']<=registry.today()<=course['closes'],409,
              'Registration is outside the term window.')
        check(not policy['deadline'] or registry.today()<=policy['deadline'],409,'The add/drop deadline has passed.')
    if policy['restrict_programme']:
        check(course['programme']==student['programme'],409,'This course is outside your programme.')
    if policy['clearance']:
        check(one(db,'SELECT 1 FROM clearance WHERE term=? AND student=? AND cleared=1',policy['term'],sid),
              409,'Registration clearance is required.')
    check(course['qualified'],409,'A previous pass is required.')
    check(course['left']+(1 if decision else 0)>0,409,'The last seat was taken. Choose another course.')
    if policy['approval'] and not decision:
        check(course['department'] in reviewers,409,'No active department head can review this course. Contact the Registrar.')
    total=sum(x['credits'] for x in existing)+course['credits']
    check(not policy['maximum'] or total<=policy['maximum'],409,'The term credit limit would be exceeded.')
    for item in existing:
        check(not conflict(db,course['offering'],item['offering']),409,'Timetable clash with '+item['code']+'.')


def plans(db,term,student=None,department=None):
    sql="""SELECT p.id,p.student,p.submitted,p.status,i.offering,o.code,c.title,c.department,s.name AS section,
           d.decision,d.reviewer,d.reason,d.reviewed FROM registration_plan p
           JOIN plan_item i ON p.id=i.plan JOIN offering o ON o.id=i.offering
           JOIN section s ON s.id=o.section JOIN course c ON c.code=o.code
           LEFT JOIN plan_decision d ON d.plan=p.id AND d.department=c.department WHERE p.term=?"""
    args=[term]
    if student:
        sql+=' AND p.student=?'
        args.append(student)
    if department:
        sql+=' AND d.department=?'
        args.append(department)
    return rows(db,sql+' ORDER BY p.id DESC,o.code',*args)


def snapshot(db,who,people,catalog):
    term=current(db)
    role=people[who]['role']
    lessons=timetable(db,term)
    if role=='Registrar':
        return dict(sessions=lessons,rooms=rows(db,'SELECT * FROM room ORDER BY id'),
                    policy=rules(db,term),plans=plans(db,term),today=registry.today(),
                    standing={sid:standing(db,sid,term) for sid,p in people.items() if p['role']=='Student'})
    by_id={x['offering']:x for x in catalog}
    if role=='Instructor':
        return dict(sessions=[x for x in lessons if x['offering'] in by_id])
    student=registry.student(db,people,who)
    policy=rules(db,term)
    held=occupied(db,who,term)
    confirmed=sum(x['credits'] for x in held if not x['plan'])
    for session in lessons:
        if session['offering'] in by_id:
            session['instructor']=by_id[session['offering']]['instructor']
    registered={x['offering'] for x in held if not x['plan']}
    pending={x['offering'] for x in held if x['plan']}
    reviewers=review_departments(people)
    for c in catalog:
        c['pending']=c['offering'] in pending
        c['approval']=bool(policy['approval'])
        if c['registered']:
            continue
        if c['pending']:
            c.update(status='Pending',blocked='Seat reserved while the department reviews your request.')
            continue
        try:
            check_add(db,student,policy,held,c,reviewers)
            c['requiresBatch']=confirmed+c['credits']<policy['minimum']
        except registry.Invalid as exc:
            if c['status']=='Eligible':
                c.update(status='Closed',blocked=str(exc))
    return dict(sessions=[x for x in lessons if x['offering'] in registered],policy=policy,
                classes=[x for x in lessons if x['offering'] in by_id],plans=plans(db,term,student=who),
                confirmed=confirmed,
                reserved=sum(x['credits'] for x in held if x['plan']),today=registry.today(),
                standing=standing(db,who,term))


def validate_plan(db,sid,people,ids,plan=None):
    from catalogue import offerings
    term=current(db)
    policy=rules(db,term)
    student=eligible_student(db,people,sid)
    held=occupied(db,sid,term,plan)
    available={x['offering']:x for x in offerings(db,sid,'Student')}
    reviewers=review_departments(people)
    departments=set()
    for key in ids:
        check(isinstance(key,str) and key in available,409,'Choose a published offering in the current term.')
        course=available[key]
        check_add(db,student,policy,held,course,reviewers,plan is not None)
        departments.add(course['department'])
        held.append(dict(offering=key,code=course['code'],credits=course['credits'],plan=None))
    check(sum(x['credits'] for x in held if not x['plan'])>=policy['minimum'],409,
          'Select courses together in Add / drop to reach the minimum of '+str(policy['minimum'])+' credits.')
    return departments


def confirm(db,sid,ids,actor):
    for offering in ids:
        row=one(db,'SELECT id,version FROM enrolment WHERE student=? AND offering=?',sid,offering)
        if row:
            rid=row['id']
            check(db.execute('DELETE FROM withdrawn WHERE id=?',(rid,)).rowcount==1,409,'Already registered.')
            version=row['version']+1
            db.execute('UPDATE enrolment SET version=? WHERE id=?',(version,rid))
        else:
            rid=sid+'-'+offering
            version=1
            db.execute("INSERT INTO enrolment VALUES(?,?,?,'Registered',1,NULL,'')",(rid,sid,offering))
        db.execute("""INSERT INTO event(id,actor,state,version,reason,time)
                      VALUES(?,?,'Registered',?,'',?)""",(rid,actor,version,now()))


def change(db,sid,people,op,d):
    from catalogue import offerings
    check(people[sid]['role']=='Student',403,'Student access required.')
    term=current(db)
    policy=rules(db,term)
    if op=='register':
        choices=[c for c in offerings(db,sid,'Student') if c['code']==d.get('code') and
                 ('offering' not in d or c['offering']==d['offering'])]
        check(len(choices)==1,403,'Choose a listed course and section.')
        ids=[choices[0]['offering']]
    else:
        check(d.get('term')==term,409,'The active term changed.')
        if op=='cancelPlan':
            key=number(d.get('id'),'Request',99999)
            updated=db.execute("""UPDATE registration_plan SET status='Cancelled'
                        WHERE id=? AND term=? AND student=? AND status='Pending'""",(key,term,sid))
            check(updated.rowcount==1,409,'This request is no longer pending.')
            return
        if op=='drop':
            check(policy['deadline'] and registry.today()<=policy['deadline'],409,
                  'Dropping is unavailable without an open add/drop deadline.')
            dates=require(db,'term',term)
            check(not dates['opens'] or registry.today()>=dates['opens'],409,'Registration has not opened.')
            key=code(d.get('offering'))
            row=one(db,"""SELECT e.* FROM active_enrolment e JOIN offering o ON e.offering=o.id
                    JOIN section s ON o.section=s.id WHERE e.student=? AND e.offering=? AND s.term=?""",sid,key,term)
            check(row and row['state']=='Registered' and type(d.get('version')) is int and
                  row['version']==d['version'],409,'Only a current, unassessed registration can be dropped.')
            remaining=sum(x['credits'] for x in occupied(db,sid,term) if x['offering']!=key and not x['plan'])
            check(remaining>=policy['minimum'],409,'Dropping would take you below the term minimum.')
            db.execute('INSERT INTO withdrawn VALUES(?)',(row['id'],))
            ids=[key]
        else:
            ids=d.get('offerings')
            check(op=='add' and isinstance(ids,list) and 1<=len(ids)<=100,400,'Select one or more courses.')
    if op!='drop':
        departments=validate_plan(db,sid,people,ids)
    status='Dropped' if op=='drop' else 'Pending' if policy['approval'] else 'Approved'
    db.execute('INSERT OR IGNORE INTO person VALUES(?)',(sid,))
    plan=db.execute('INSERT INTO registration_plan(student,term,submitted,status) VALUES(?,?,?,?)',
                    (sid,term,now(),status)).lastrowid
    db.executemany('INSERT INTO plan_item VALUES(?,?)',[(plan,k) for k in ids])
    if status=='Pending':
        db.executemany('INSERT INTO plan_decision(plan,department) VALUES(?,?)',[(plan,k) for k in departments])
        for dept in departments:
            notices.send(db,people,notices.recipients(people,HEAD,dept),f'plan/{plan}/{dept}/submitted',
                         'Review','Registration request',f'Request #{plan} is ready for departmental review.')
    elif status=='Approved':
        confirm(db,sid,ids,sid)


def decide(folder,actor,people,msg):
    person=people[actor]
    check(person['role']==HEAD and person.get('active',True),403,'Department access required.')
    dept=person['department']
    check(msg.get('department',dept)==dept,403,'Outside your department.')
    key=number(msg.get('id'),'Request',99999)
    decision=msg.get('decision')
    check(decision in ('Approved','Rejected'),400,'Choose a decision.')
    reason=text(msg.get('reason'),'a decision note',400)
    with closing(sqlite3.connect(folder/'sample.sqlite3',timeout=10)) as db,db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        check(msg.get('series')==db.execute('SELECT series FROM meta').fetchone()[0],409,'The sample changed. Refresh records.')
        plan=one(db,"""SELECT p.*,d.decision FROM registration_plan p JOIN plan_decision d ON d.plan=p.id
                       WHERE p.id=? AND d.department=? AND p.term=?""",key,dept,current(db))
        check(plan,403,'Request outside your department or current term.')
        check(plan['status']=='Pending' and not plan['decision'],409,'This request has already been decided or cancelled.')
        db.execute('UPDATE plan_decision SET decision=?,reviewer=?,reason=?,reviewed=? WHERE plan=? AND department=?',
                   (decision,actor,reason,now(),key,dept))
        if decision=='Rejected':
            db.execute("UPDATE registration_plan SET status='Rejected' WHERE id=?",(key,))
        elif not one(db,'SELECT 1 FROM plan_decision WHERE plan=? AND decision IS NULL',key):
            ids=[x[0] for x in db.execute('SELECT offering FROM plan_item WHERE plan=?',(key,))]
            validate_plan(db,plan['student'],people,ids,key)
            db.execute("UPDATE registration_plan SET status='Approved' WHERE id=?",(key,))
            confirm(db,plan['student'],ids,actor)
        overall=one(db,'SELECT status FROM registration_plan WHERE id=?',key)['status']
        notices.send(db,people,[plan['student']],f'plan/{key}/{dept}/review','Decision',
                     f'{dept} registration decision',f'Request #{key} · {decision} by {dept}. Overall status · {overall}.')
        db.execute('UPDATE meta SET revision=lower(hex(randomblob(16)))')
