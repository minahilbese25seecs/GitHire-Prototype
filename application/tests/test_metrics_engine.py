from datetime import datetime,timezone,timedelta
import pytest
from application.services.metrics_engine import score,language_share
NOW=datetime(2026,11,18,tzinfo=timezone.utc)

def repo(days=1,month=None,evidence=(),fork=False):
    return {'last_pushed_at':month or NOW-timedelta(days=days),'evidence':list(evidence),'fork':fork,'languages':[]}
def evidence(sid=1,name='React'):return {'skill_id':sid,'skill_name':name}
def test_weighted_skill_match():
    result=score([repo(evidence=[evidence()])],[{'skill_id':1,'priority':'Mandatory'},{'skill_id':2,'priority':'Preferred'}],NOW)
    assert result['breakdown']['role']['points']==2.4
    assert len(result['missing'])==1

def test_activity_cap_and_forks():
    result=score([repo() for _ in range(7)]+[repo(fork=True,evidence=[evidence()])],[{'skill_id':1,'priority':'Mandatory'}],NOW)
    assert result['breakdown']['activity']['points']==3
    assert result['breakdown']['role']['points']==0

def test_all_components_reach_ten():
    repos=[repo(month=datetime(2026,m,1,tzinfo=timezone.utc),evidence=[evidence(1,'React'),evidence(2,'Automated tests'),evidence(3,'Docker'),evidence(4,'GitHub Actions')]) for m in range(6,12)]
    result=score(repos,[{'skill_id':1,'priority':'Mandatory'}],NOW)
    assert result['total']==10
    assert result['months']==6

def test_empty_and_zero_languages():
    assert score([],[],NOW)['total']==0
    assert language_share([])==[]
    assert language_share([{'languages':[{'language_name':'Python','byte_count':0}]}])[0]['language_percentage']==0

def test_language_aggregation_not_repo_counts():
    rows=language_share([{'languages':[{'language_name':'Python','byte_count':30}]},{'languages':[{'language_name':'Python','byte_count':30},{'language_name':'JavaScript','byte_count':40}]}])
    assert rows[0]['language_percentage']==60
    assert sum(r['language_percentage'] for r in rows)==100

def test_negative_language_bytes_rejected():
    with pytest.raises(ValueError):language_share([{'languages':[{'language_name':'x','byte_count':-1}]}])

def test_boundary_and_future_timestamps():
    result=score([repo(days=180),repo(days=181),repo(days=-2),repo(month=None,days=500)],[],NOW)
    assert result['recent_repos']==1
    assert result['total']<=6

def test_naive_dates_are_utc_and_duplicate_months_count_once():
    result=score([repo(month=datetime(2026,11,2)),repo(month=datetime(2026,11,3))],[],NOW)
    assert result['months']==1
    assert result['breakdown']['consistency']['points']==.25
