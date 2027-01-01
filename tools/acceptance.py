"""Summarize signed review records. Never infer approval from automated tests."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

DOCS=Path(__file__).resolve().parents[1]/'docs'


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def usability(records):
    seen=set()
    scores=[]
    timely=0
    for row in records:
        who=row['Participant'].strip()
        if not who or who in seen:
            raise ValueError('Use a distinct anonymous code for every participant.')
        seen.add(who)
        minutes=float(row['Minutes'])
        if not math.isfinite(minutes) or minutes<0:
            raise ValueError('Use elapsed minutes.')
        if any(row[key] not in ('Yes','No') for key in ('Unaided','Completed')):
            raise ValueError('Use Yes or No for task outcomes.')
        timely+=row['Unaided']==row['Completed']=='Yes' and minutes<=10
        answers=[int(row['Q'+str(i)]) for i in range(1,11)]
        if not all(1<=v<=5 for v in answers):
            raise ValueError('Each SUS response must be from 1 to 5.')
        scores.append(2.5*sum(v-1 if i%2==0 else 5-v for i,v in enumerate(answers)))
    return dict(participants=len(seen),unaidedWithinTenMinutes=timely,
                meanSUS=round(mean(scores),2) if scores else None,
                minimumSample=len(scores)>=10,meanTarget=bool(scores) and mean(scores)>=68)


def review(records,study):
    must=set()
    links={}
    for row in rows(DOCS/'Requirements.csv'):
        req=row['Requirement']
        if row['Priority']=='Must':
            must.add(req)
        for key in row['Verification route'].split(','):
            links.setdefault(key.strip(),set()).add(req)
    if len(records)!=len(links) or set(r['Case'] for r in records)!=set(links):
        raise ValueError('Provide one row per registered case and supplementary check.')
    verified=set()
    completed=set()
    for item in records:
        key=item['Case']
        if set(item['Requirements'].split())!=links[key]:
            raise ValueError('Requirements mismatch for '+key)
        decision=item['Decision']
        if decision=='Pending':
            continue
        if decision not in ('Pass','Fail') or not all(item[k].strip() for k in ('Evidence','Reviewer')):
            raise ValueError('Record a reviewer and evidence for each Pass or Fail.')
        completed.add(key)
        if decision=='Pass':
            verified.add(key)
    missing=sorted(r for r in must if any(r in reqs and key not in verified for key,reqs in links.items()))
    count=sum(key.startswith('TC-') for key in verified)
    supplemental={key for key in links if not key.startswith('TC-')}
    return dict(mustTotal=len(must),mustOutstanding=missing,passedCases=count,
                caseTarget=count>=23,supplementaryCompleted=len(completed&supplemental),
                pending=sorted(set(links)-completed),failed=sorted(completed-verified),
                study=usability(study),releaseDecision='Requires university review')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cases',type=Path,default=DOCS/'Acceptance-cases.csv')
    parser.add_argument('--study',type=Path,default=DOCS/'Usability.csv')
    args=parser.parse_args()
    print(json.dumps(review(rows(args.cases),rows(args.study)),indent=2))
