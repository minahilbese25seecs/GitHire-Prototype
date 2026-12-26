"""Opt-in real MySQL tests. Use a separate database: RUN_DB_TESTS=1 DB_NAME=githire_test.
Never point these tests at your recruitment database. Test-created rows are cleaned.
"""
from datetime import datetime
import os
import uuid
import pytest
if os.getenv('RUN_DB_TESTS') != '1':
    pytest.skip('Live MySQL tests are opt-in.', allow_module_level=True)
from mysql.connector import Error as MySQLError
from database.api import recruiter_repo as recruiters,requisition_repo as jobs,candidate_repo as candidates,application_repo as apps
from database.member_4_integration.connection import transaction,dict_cursor,RecordNotFoundError,fetch_one
from database.member_4_integration.settings import get_settings
pytestmark=pytest.mark.integration

@pytest.fixture
def db_case(monkeypatch):
    from application.config.settings import get_settings as app_settings
    monkeypatch.setenv('APP_STORAGE','mysql')
    app_settings.cache_clear()
    if os.getenv('RUN_DB_TESTS')!='1':pytest.skip('Set RUN_DB_TESTS=1 with a separate initialized MySQL test database.')
    if not get_settings().db_name.endswith('_test'):pytest.fail('DB_NAME must end in _test to protect real data.')
    token=uuid.uuid4().hex[:15];username='test-'+token
    one=recruiters.register('Test Owner',f'{token}@example.test','TestPassword-12345')
    two=recruiters.register('Other Owner',f'{token}-other@example.test','TestPassword-12345')
    skill=next(s for s in jobs.list_skills() if s['skill_name']=='Python')
    req=jobs.create(one['recruiter_id'],'Test API role','Backend',[{'skill_id':skill['skill_id'],'priority':'Mandatory'}])
    profile={'github_username':username,'display_name':'Before refresh','public_repos':1,'followers':1}
    repo={'github_repo_id':int(token[:10],16),'repo_name':'api','html_url':f'https://github.com/{username}/api','default_branch':'main','stars_count':2,'forks_count':0,'last_pushed_at':datetime(2026,11,1),'languages':[{'language_name':'Python','byte_count':80},{'language_name':'JavaScript','byte_count':20}],'evidence':[{'skill_id':skill['skill_id'],'artifact_type':'Route','file_path':'api/main.py','github_file_url':f'https://github.com/{username}/api/blob/main/api/main.py'}]}
    cid=None
    try:
        cid=candidates.refresh_snapshot(profile,[repo])
        aid=apps.create(one['recruiter_id'],req,cid,8)
        yield dict(owner=one['recruiter_id'],other=two['recruiter_id'],req=req,cid=cid,aid=aid,profile=profile,repo=repo,skill=skill)
    finally:
        with transaction() as conn,dict_cursor(conn) as cur:
            cur.execute('DELETE a FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id WHERE j.recruiter_id=%s',(one['recruiter_id'],))
            cur.execute('DELETE FROM job_requisitions WHERE recruiter_id=%s',(one['recruiter_id'],))
            cur.execute('DELETE FROM candidates WHERE github_username=%s',(username,))
            cur.execute('DELETE FROM recruiters WHERE recruiter_id IN (%s,%s)',(one['recruiter_id'],two['recruiter_id']))

def test_failed_refresh_restores_entire_previous_snapshot(db_case):
    d=db_case;before=candidates.get_snapshot(d['cid'])
    bad=dict(d['repo'],evidence=[dict(d['repo']['evidence'][0],skill_id=2147483647)])
    with pytest.raises(MySQLError):candidates.refresh_snapshot(dict(d['profile'],display_name='Should roll back'),[bad])
    after=candidates.get_snapshot(d['cid'])
    assert after==before
    assert float(apps.get(d['owner'],d['aid'])['readiness_score'])==8

def test_successful_refresh_replaces_children_and_invalidates_score(db_case):
    d=db_case;before=candidates.get_snapshot(d['cid'])
    candidates.refresh_snapshot(dict(d['profile'],display_name='After refresh'),[dict(d['repo'],languages=[{'language_name':'Python','byte_count':100}])])
    after=candidates.get_snapshot(d['cid'])
    assert after['profile']['display_name']=='After refresh'
    assert len(after['repositories'])==1
    assert len(after['repositories'][0]['languages'])==1
    assert after['repositories'][0]['repo_id']!=before['repositories'][0]['repo_id']
    assert apps.get(d['owner'],d['aid'])['readiness_score'] is None

def test_stage_trigger_only_records_real_changes(db_case):
    d=db_case
    apps.update_stage(d['owner'],d['aid'],'Shortlisted')
    apps.update_stage(d['owner'],d['aid'],'Shortlisted')
    logs=apps.audit_history(d['owner'],d['aid'])
    assert len(logs)==1
    assert logs[0]['old_stage']=='Sourced' and logs[0]['new_stage']=='Shortlisted'

def test_sql_views_do_not_double_count_evidence(db_case):
    d=db_case;repo=dict(d['repo'],evidence=d['repo']['evidence']+[dict(d['repo']['evidence'][0],file_path='api/other.py')])
    candidates.refresh_snapshot(d['profile'],[repo])
    row=candidates.evidence_matrix(d['owner'],d['req'])[0]
    assert row['mandatory_matched']==1 and row['mandatory_total']==1
    languages=candidates.language_summary(d['cid'])
    assert float(languages[0]['language_percentage'])==80
    assert sum(float(x['language_percentage']) for x in languages)==100

def test_job_update_is_atomic_on_invalid_skill(db_case):
    d=db_case;before=jobs.get(d['owner'],d['req'])
    with pytest.raises(MySQLError):jobs.update(d['owner'],d['req'],'Should roll back','Frontend','Open',[{'skill_id':2147483647,'priority':'Mandatory'}])
    assert jobs.get(d['owner'],d['req'])==before

def test_ownership_and_private_notes(db_case):
    d=db_case;apps.add_note(d['owner'],d['aid'],'Private note')
    assert apps.list_notes(d['other'],d['aid'])==[]
    assert apps.get(d['other'],d['aid']) is None
    with pytest.raises(RecordNotFoundError):apps.update_stage(d['other'],d['aid'],'Hired')
    with pytest.raises(RecordNotFoundError):apps.save_draft(d['other'],d['aid'],candidate_summary='Unauthorized')

def test_duplicate_sourcing_preserves_stage_and_notes(db_case):
    d=db_case;apps.update_stage(d['owner'],d['aid'],'Interview');apps.add_note(d['owner'],d['aid'],'Keep this')
    assert apps.create(d['owner'],d['req'],d['cid'],0)==d['aid']
    assert apps.get(d['owner'],d['aid'])['current_stage']=='Interview'
    assert len(apps.list_notes(d['owner'],d['aid']))==1

def test_explicit_delete_cascades_notes_drafts_audit(db_case):
    d=db_case;apps.add_note(d['owner'],d['aid'],'Remove with application');apps.save_draft(d['owner'],d['aid'],candidate_summary='Draft');apps.update_stage(d['owner'],d['aid'],'Rejected')
    apps.delete(d['owner'],d['aid'])
    for table in ('recruiter_notes','ai_drafts','stage_audit_log'):
        # Table names are a fixed internal allowlist, not user input.
        assert fetch_one('SELECT COUNT(*) AS n FROM '+table+' WHERE app_id=%s',(d['aid'],))['n']==0

def test_authentication_and_live_ui_workflow(db_case,monkeypatch):
    from streamlit.testing.v1 import AppTest
    from application.config.settings import PROJECT_ROOT
    d=db_case;user=recruiters.get_recruiter(d['owner'])
    assert recruiters.authenticate(user['email'],'wrong-password') is None

    at=AppTest.from_file(str(PROJECT_ROOT/'app.py'),default_timeout=30).run()
    at.text_input(key='login_email').set_value(user['email'])
    at.text_input(key='login_password').set_value('TestPassword-12345')
    next(b for b in at.button if b.label=='Open workspace').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace'].owner == d['owner']
    for page in ['ui/page_requisitions.py','ui/page_candidate_scan.py','ui/page_compare_pipeline.py','ui/page_outreach.py']:
        at.switch_page(page).run()
        assert not at.exception,[x.message for x in at.exception]
        assert not at.error,[x.value for x in at.error]
    at.text_area[0].set_value('An edited summary').run()
    assert not apps.list_drafts(d['owner'],d['aid'])
    next(b for b in at.button if b.label=='Save draft').click().run()
    assert not at.exception and not at.error
    assert len(apps.list_drafts(d['owner'],d['aid']))==1

def test_scan_service_persists_analyzed_evidence(db_case,monkeypatch):
    from application.services.recruitment_service import Workspace
    d=db_case
    # Contract test for GitHub → analyzer → procedure → SQL readback. HTTP
    # behavior itself is tested independently, including a recorded real smoke check.
    snapshot={'profile':d['profile'],'repositories':[dict(d['repo'],files=['api/main.py','requirements.txt'],manifests={'requirements.txt':'fastapi>=0.100\nmysql-connector-python>=9'})]}
    class Client:
        def scan(self,username,progress=None):return snapshot
    monkeypatch.setattr('application.services.recruitment_service.GitHubClient',Client)
    ws=Workspace(recruiters.get_recruiter(d['owner']))
    assert ws.scan(d['profile']['github_username'])==d['cid']
    result=ws.analysis(d['cid'],d['req'])
    names={e['skill_name'] for r in result['repositories'] for e in r['evidence']}
    assert {'Python','FastAPI','MySQL'}<=names
    assert result['track']=='Backend'
    assert result['indicator']['breakdown']['role']['points']==4


def test_draft_duplicates_and_delete(db_case):
    owner, aid = db_case['owner'], db_case['aid']
    did = apps.save_draft(owner,aid,'A summary')
    with pytest.raises(ValueError,match='already saved'):
        apps.save_draft(owner,aid,' A  summary ')
    second = apps.save_draft(owner,aid,None,'Subject','Body')
    with pytest.raises(ValueError,match='already saved'):
        apps.edit_draft(owner,aid,did,None,'Subject','Body')
    with pytest.raises(RecordNotFoundError):
        apps.delete_draft(db_case['other'],aid,did)
    apps.delete_draft(owner,aid,did)
    assert [r['draft_id'] for r in apps.list_drafts(owner,aid)] == [second]

def test_interviews_archive_and_cascade(db_case):
    from database.api import interview_repo as interviews
    d=db_case
    owner,aid=d['owner'],d['aid']
    pack=[dict(repository='api',question=f'Explain case {i}',expected_answer='Cover edge cases') for i in range(5)]
    apps.update_stage(owner,aid,'Interview')
    interviews.save(owner,aid,pack,None)
    assert interviews.get(owner,aid)==pack
    with pytest.raises(RecordNotFoundError):
        interviews.get(d['other'],aid)
    with pytest.raises(ValueError):
        interviews.save(owner,aid,pack,pack)
    with pytest.raises(ValueError):
        interviews.delete(owner,aid,None)
    apps.update_stage(owner,aid,'Rejected')
    assert apps.restore(owner,aid)=='Interview'
    assert interviews.get(owner,aid)==pack
    apps.update_stage(owner,aid,'Rejected')
    apps.delete_rejected(owner,aid)
    assert not fetch_one('SELECT 1 FROM interview_questions WHERE app_id=%s',(aid,))