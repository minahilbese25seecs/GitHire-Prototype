"""An explainable portfolio indicator, not a validated hiring/quality score."""
from collections import defaultdict
from datetime import datetime, timezone, timedelta

def _date(value):
    if not value:return None
    if isinstance(value,str):value=datetime.fromisoformat(value.replace('Z','+00:00'))
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

def language_share(repositories):
    totals=defaultdict(int)
    for repo in repositories:
        for item in repo.get('languages',[]):
            amount=int(item['byte_count'])
            if amount<0:raise ValueError('Language byte counts cannot be negative.')
            totals[item['language_name']]+=amount
    total=sum(totals.values())
    return [{'language_name':name,'total_bytes':amount,'language_percentage':amount/total*100 if total else 0.0}
            for name,amount in sorted(totals.items(),key=lambda v:(-v[1],v[0]))]

def score(repositories,requirements,now=None):
    now=_date(now or datetime.now(timezone.utc))
    repos=[r for r in repositories if not r.get('fork',False)]
    detected={e['skill_id'] for r in repos for e in r.get('evidence',[])}
    requirements=list({s['skill_id']:s for s in requirements}.values())
    matched=[s for s in requirements if s['skill_id'] in detected]
    missing=[s for s in requirements if s['skill_id'] not in detected]
    weight=lambda s:1.5 if s['priority']=='Mandatory' else 1.0
    denominator=sum(weight(s) for s in requirements)
    role=4*sum(weight(s) for s in matched)/denominator if denominator else 0.0
    dates=[_date(r.get('last_pushed_at')) for r in repos]
    dates=[d for d in dates if d and d<=now]
    recent=sum(now-timedelta(days=180)<=d for d in dates)
    activity=min(recent,5)/5*3
    months={(d.year,d.month) for d in dates if now-timedelta(days=365)<=d}
    # Explicit policy for the prompt's unspecified month scaling: 6 months=1.5.
    month_score=min(len(months),6)/6*1.5
    names={e.get('skill_name','') for r in repos for e in r.get('evidence',[])}
    hygiene={'Tests':bool(names&{'Automated tests','Pytest','Jest'}),'Docker':bool(names&{'Docker','Docker Compose'}),'CI': 'GitHub Actions' in names}
    hygiene_score=sum(hygiene.values())*.5
    breakdown={
      'role':{'points':round(role,2),'maximum':4,'explanation':f'{len(matched)}/{len(requirements)} required skills have evidence; Mandatory ×1.5, Preferred ×1.0.' if requirements else 'No job skills selected. Role evidence is 0/4; choose a job for a meaningful match.'},
      'activity':{'points':round(activity,2),'maximum':3,'explanation':f'{recent} non-fork repositories last pushed in 180 days; capped at 5 repositories.'},
      'consistency':{'points':round(month_score,2),'maximum':1.5,'explanation':f'{len(months)} distinct months represented by latest repository push dates in 365 days; 6 months reaches the cap. This is a proxy, not commit history.'},
      'hygiene':{'points':round(hygiene_score,2),'maximum':1.5,'explanation':'0.5 each for test, Docker and CI evidence. Presence does not establish execution or quality.'},
    }
    return {'total':round(min(10,role+activity+month_score+hygiene_score),2),'breakdown':breakdown,'matched':matched,'missing':missing,'hygiene':hygiene,'recent_repos':recent,'months':len(months)}
