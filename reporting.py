"""Read-only Phase 13 projections shared by the browser, CSV and PDF."""
import csv
from fractions import Fraction
from io import StringIO

import assessment
import registry
from directory import check, HEAD
from registry import rows

FIELDS={
    'enrolment':[('capacity','Capacity'),('enrolled','Enrolled'),('reserved','Reserved'),('available','Available')],
    'performance':[('enrolled','Enrolled'),('released','Released'),('pending','Unreleased'),('passed','Passed'),
                   ('failed','Failed'),('average','Mean mark'),('rate','Pass rate (%)')]
}


def transcript(db,actor,people):
    learner=registry.student(db,people,actor)
    items=assessment.results(db,actor)
    repeats=assessment.policy(db)['repeats']
    gpa=assessment.gpa(items,repeats)
    fields=('code','title','section','credits','mark','grade','points','scale','termId')
    return dict(kind='transcript',date=registry.today(),student=actor,name=learner['name'],
                programme=learner['programme'],repeats=repeats,gpa=gpa,
                items=[dict({k:r[k] for k in fields},included=r['id'] in gpa['included']) for r in items])


def metrics(row):
    count=row['released']
    marks=row.pop('hundredths')
    row.update(available=row['capacity']-row['enrolled']-row['reserved'],
               pending=row['enrolled']-count,failed=count-row['passed'],
               average=assessment.rounded(Fraction(marks,100*count)) if count else None,
               rate=assessment.rounded(Fraction(100*row['passed'],count)) if count else None)


def snapshot(db,actor,people,msg):
    role=people[actor]['role']
    kind=msg.get('kind')
    check(msg.get('role',role)==role and msg.get('student',actor)==actor and
          msg.get('department',people[actor]['department'])==people[actor]['department']
          and msg.get('instructor',actor)==actor,403,'Outside your reporting scope.')
    check(msg.get('format','view') in ('view','csv','pdf'),400,'Choose a report format.')
    if kind=='transcript':
        check(role=='Student',403,'Only students can download their own transcript.')
        check(msg.get('format')!='csv' and 'term' not in msg,400,'Use the full PDF transcript.')
        return transcript(db,actor,people)
    check(role in ('Registrar',HEAD,'Instructor'),403,'Academic staff access required.')
    check(kind in ('enrolment','performance'),400,'Choose a report.')
    terms=rows(db,'SELECT id,name,active FROM academic_term ORDER BY active DESC,rowid DESC')
    term=next((t for t in terms if t['id']==msg.get('term',terms[0]['id'])),None)
    check(term,400,'Select an academic term.')
    params=[term['id']]
    scope='All departments'
    where='s.term=? AND NOT EXISTS(SELECT 1 FROM draft_offering d WHERE d.id=o.id)'
    if role!='Registrar':
        dept=people[actor]['department']
        check(dept,403,'A department assignment is required.')
        where+=' AND c.department=?'
        params.append(dept)
        scope=dept+' department'
        if role=='Instructor':
            where+=' AND o.instructor=?'
            params.append(actor)
            scope='My sections · '+dept
    # Group seats and grades separately. Combining them before grouping would multiply both.
    items=rows(db,assessment.RELEASES+""",
        seats AS (SELECT offering,count(*)-count(plan) AS enrolled,count(plan) AS reserved
                  FROM places GROUP BY offering),
        marks AS (SELECT e.offering,count(*) AS released,sum(su.points>0) AS passed,
                         sum(CAST(round(su.total*100) AS INTEGER)) AS hundredths
                  FROM releases JOIN submission su USING(id,version)
                  JOIN active_enrolment e ON e.id=su.id GROUP BY e.offering)
        SELECT o.code,c.title,s.name AS section,c.department,o.capacity,
               coalesce(p.enrolled,0) AS enrolled,coalesce(p.reserved,0) AS reserved,
               coalesce(m.released,0) AS released,coalesce(m.passed,0) AS passed,coalesce(m.hundredths,0) AS hundredths
        FROM offering o JOIN course c ON o.code=c.code JOIN section s ON s.id=o.section
        LEFT JOIN seats p ON p.offering=o.id LEFT JOIN marks m ON m.offering=o.id
        WHERE """+where+' ORDER BY c.department,o.code,s.name,o.id',*params)
    totals={k:sum(r[k] for r in items) for k in ('capacity','enrolled','reserved','released','passed','hundredths')}
    for r in items+[totals]:
        metrics(r)
    return dict(kind=kind,scope=scope,term=term,terms=terms,date=registry.today(),
                items=items,totals=totals,columns=FIELDS[kind])


def safe_cell(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):
        return "'"+value
    return value


def export(data,fmt):
    name='AMS-'+data['kind']+'-'+data['date']+'.'+fmt
    if fmt=='pdf':
        from documents import render
        return render(data),'application/pdf',name
    out=StringIO(newline='')
    writer=csv.writer(out)
    writer.writerow(['Term','Scope','Department','Course','Title','Section']+[label for k,label in data['columns']])
    for row in data['items']+[data['totals']]:
        cells=[data['term']['name'],data['scope'],row.get('department','Total'),row.get('code'),
               row.get('title'),row.get('section')]+[row[k] for k,label in data['columns']]
        writer.writerow(map(safe_cell,cells))
    return out.getvalue().encode('utf-8-sig'),'text/csv; charset=utf-8',name
