"""Academic catalogue, offering identity and the v0 (7.1) to v1 migration."""
import json
from pathlib import Path

SEED = json.loads(Path(__file__).with_name('demo.json').read_text(encoding='utf-8'))
TABLES = ('department','person','course','academic_term','section','offering','prior_pass')
SCHEMA = """
CREATE TABLE department(id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE person(id TEXT PRIMARY KEY);
CREATE TABLE course(code TEXT PRIMARY KEY, title TEXT NOT NULL, department TEXT NOT NULL REFERENCES department,
    prerequisite TEXT REFERENCES course, icon TEXT NOT NULL, tone TEXT NOT NULL);
CREATE TABLE academic_term(id TEXT PRIMARY KEY, name TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)));
CREATE UNIQUE INDEX current_term ON academic_term(active) WHERE active=1;
CREATE TABLE section(id TEXT PRIMARY KEY, term TEXT NOT NULL REFERENCES academic_term, name TEXT NOT NULL, UNIQUE(term,name));
CREATE TABLE offering(id TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES course, section TEXT NOT NULL REFERENCES section,
    instructor TEXT NOT NULL REFERENCES person, capacity INTEGER NOT NULL CHECK(capacity>0), UNIQUE(code,section));
CREATE TABLE prior_pass(student TEXT REFERENCES person, code TEXT REFERENCES course, PRIMARY KEY(student,code));
CREATE TABLE new_enrolment(
    id TEXT PRIMARY KEY, student TEXT NOT NULL REFERENCES person, offering TEXT NOT NULL REFERENCES offering,
    state TEXT NOT NULL CHECK(state IN ('Registered','Submitted','Returned','Published')),
    version INTEGER NOT NULL CHECK(version>0), mark INTEGER CHECK(mark BETWEEN 0 AND 100),
    reason TEXT NOT NULL, UNIQUE(student,offering),
    CHECK((mark IS NULL AND state='Registered') OR (mark IS NOT NULL AND state!='Registered')));
CREATE INDEX enrolment_offering ON new_enrolment(offering);
"""


def migrate(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version in (1,2,3,4,5):
        return
    if version:
        raise RuntimeError('Unsupported academic database version')
    # Preserve event foreign keys while replacing the registration uniqueness constraint.
    db.execute('PRAGMA foreign_keys=OFF')
    try:
        db.execute('BEGIN IMMEDIATE')
        for statement in SCHEMA.split(';'):
            if statement.strip():
                db.execute(statement)
        db.executemany('INSERT INTO department VALUES(?,?)', SEED['departments'].items())
        db.executemany('INSERT INTO person VALUES(?)', [(p,) for p in SEED['people']])
        db.executemany('INSERT INTO course VALUES(:code,:title,:department,:prerequisite,:icon,:tone)',
                       [dict({'prerequisite':None},**c) for c in SEED['courses']])
        db.executemany('INSERT INTO academic_term VALUES(:id,:name,:active)', SEED['terms'])
        db.executemany('INSERT INTO section VALUES(:id,:term,:name)', SEED['sections'])
        db.executemany('INSERT INTO offering VALUES(:id,:code,:section,:instructor,:capacity)', SEED['offerings'])
        db.executemany('INSERT INTO prior_pass VALUES(?,?)',
                       [(p,c) for p,codes in SEED['passes'].items() for c in codes])
        # The original three offering IDs are their legacy course codes.
        db.execute('INSERT INTO new_enrolment SELECT id,student,code,state,version,mark,reason FROM enrolment ORDER BY rowid')
        db.execute('DROP TABLE enrolment')
        db.execute('ALTER TABLE new_enrolment RENAME TO enrolment')
        if db.execute('PRAGMA foreign_key_check').fetchone():
            raise RuntimeError('Migration found an unknown person, offering or record')
        db.execute('PRAGMA user_version=1')
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.execute('PRAGMA foreign_keys=ON')


def offerings(db, actor, role, department=None):
    from registry import today
    sql = """SELECT o.id AS offering,o.code,c.title,c.department,c.prerequisite,c.icon,c.tone,
             c.credits,c.programme,s.name AS sectionName,dates.opens,dates.closes,
             o.capacity,o.instructor,s.id AS section,t.id AS term,t.name AS termName,
             o.capacity-(SELECT count(*) FROM places e WHERE e.offering=o.id) AS remaining
             FROM offering o JOIN course c ON c.code=o.code JOIN section s ON s.id=o.section
             JOIN academic_term t ON t.id=s.term LEFT JOIN term_dates dates ON dates.id=t.id
             WHERE t.active=1 AND NOT EXISTS(SELECT 1 FROM draft_offering WHERE id=o.id)"""
    args = ()
    if role == 'Instructor':
        sql += ' AND o.instructor=? AND c.department=?'
        args = (actor,department)
    out = []
    for row in db.execute(sql+' ORDER BY o.rowid', args):
        c = dict(row)
        c['left'] = c.pop('remaining')
        if role == 'Student':
            c['registered'] = bool(db.execute('SELECT 1 FROM active_enrolment WHERE student=? AND offering=?',
                                               (actor,c['offering'])).fetchone())
            c['qualified'] = not c['prerequisite'] or bool(db.execute(
                'SELECT 1 FROM prior_pass WHERE student=? AND code=?',(actor,c['prerequisite'])).fetchone())
            other=db.execute("""SELECT 1 FROM active_enrolment e JOIN offering o ON e.offering=o.id
                JOIN section s ON o.section=s.id WHERE e.student=? AND o.code=? AND s.term=?""",
                (actor,c['code'],c['term'])).fetchone()
            c['blocked']=('' if c['registered'] else 'Already registered in another section.' if other else
                          'Registration runs from '+c['opens']+' to '+c['closes']+' (Addis Ababa time).'
                          if c['opens'] and not c['opens']<=today()<=c['closes'] else '')
            c['status'] = ('Registered' if c['registered'] else 'Closed' if c['blocked'] else 'Prerequisite' if not c['qualified']
                           else 'Full' if c['left'] <= 0 else 'Eligible')
        else:
            c['status'] = None
        out.append(c)
    return out
