from unittest.mock import Mock
import pytest
import requests
from application.services.github_client import GitHubClient,GitHubError,RateLimitError

def response(data,status=200,headers=None):
    r=Mock(status_code=status,ok=status<400,headers=headers or {})
    r.json.return_value=data;return r

def client(items):
    session=Mock();session.headers={};session.get.side_effect=items
    return GitHubClient(token='',session=session)

def test_forks_removed_and_pages_followed():
    page=[{'name':str(i),'fork':True} for i in range(100)]
    c=client([response(page),response([{'name':'own','fork':False}])])
    assert c.active_repositories('user')[0]['name']=='own'
    assert c.session.get.call_args_list[1].kwargs['params']['page']==2

def test_rate_limit_not_empty_snapshot():
    c=client([response({'message':'API rate limit exceeded'},403,{'X-RateLimit-Remaining':'0'})])
    with pytest.raises(RateLimitError):c.profile('user')

def test_truncated_tree_is_explicit_failure():
    c=client([response({'Python':100}),response({'tree':[],'truncated':True})])
    with pytest.raises(GitHubError,match='truncated'):c.inspect_repository('user',{'name':'repo','id':1,'html_url':'x'})

def test_missing_user_and_organization():
    with pytest.raises(GitHubError):client([response({},404)]).profile('missing')
    with pytest.raises(GitHubError,match='individual'):client([response({'type':'Organization'})]).profile('org')
