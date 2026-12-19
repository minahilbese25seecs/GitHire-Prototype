from datetime import datetime
import json
import pytest
from application.config.settings import get_settings
from application.services import local_workspace as local
from application.services.recruitment_service import Workspace, register, authenticate
from application.services.local_store import Store


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setenv('APP_STORAGE', 'local')
    monkeypatch.setenv('APP_DATA_DIR', str(tmp_path))
    get_settings.cache_clear()
    user = register('Recruiter One', 'one@example.test', 'Password-One!123')
    other = register('Recruiter Two', 'two@example.test', 'Password-Two!123')
    workspace = Workspace(user)
    rid = workspace.create_job('Backend role', 'Backend', [{'skill_id': 1, 'priority': 'Mandatory'}])
    snapshot = {'profile': {'github_username': 'external-person', 'display_name': 'External Person',
                          'public_repos': 1, 'followers': 3, 'bio': 'API projects', 'location': 'Remote'},
                'repositories': [{'github_repo_id': 12345, 'repo_name': 'external-api',
                    'html_url': 'https://github.com/external-person/external-api', 'default_branch': 'main',
                    'stars_count': 3, 'forks_count': 0, 'last_pushed_at': datetime(2026, 11, 1),
                    'created_at': datetime(2025, 1, 1), 'languages': [{'language_name': 'Python', 'byte_count': 500}],
                    'files': ['api/main.py', 'requirements.txt'], 'manifests': {'requirements.txt': 'fastapi\n'}}]}
    class Client:
        def scan(self, username, progress=None):
            assert username == 'external-person'
            return snapshot
        def search(self, query):
            return [{'username': 'external-person', 'url': 'https://github.com/external-person', 'avatar': ''}]
    monkeypatch.setattr(local, 'GitHubClient', Client)
    yield workspace, user, other, rid, tmp_path, snapshot
    get_settings.cache_clear()


def test_real_workflow_persists_across_new_workspace_objects(case, monkeypatch):
    ws, user, other, rid, folder, _ = case
    assert isinstance(ws, local.LocalWorkspace)
    assert ws.candidates() == []
    assert ws.search('any query')[0]['username'] == 'external-person'
    cid = ws.scan('external-person')
    assert ws.analysis(cid, rid)['track'] == 'Backend'
    assert ws.analysis(cid, rid)['indicator']['breakdown']['role']['points'] == 4
    aid = ws.source(cid, rid)
    ws.stage(aid, 'Interview'); ws.stage(aid, 'Interview')
    ws.add_note(aid, 'Ask about the API design')
    # Exercise the existing AI service path with a controlled provider result.
    calls = []
    def generate(analysis, job, kind):
        calls.append(kind)
        return {'candidate_summary': 'Public work includes external-api.', 'source': 'AI · test', 'warning': ''}
    monkeypatch.setattr(local, 'generate', generate)
    preview = ws.draft(aid, 'summary')
    assert not ws.drafts(aid)
    ws.save_draft(aid, preview['candidate_summary'], None, None)
    draft = ws.drafts(aid)[0]
    ws.edit_draft(aid, draft['draft_id'], 'Reviewed summary', None, None)
    assert calls == ['summary']
    assert ws.source(cid, rid) == aid
    fresh = Workspace(authenticate('one@example.test', 'Password-One!123'))
    assert fresh.application(aid)['current_stage'] == 'Interview'
    assert fresh.notes(aid)[0]['note_text'] == 'Ask about the API design'
    assert fresh.drafts(aid)[0]['candidate_summary'] == 'Reviewed summary'
    assert len(fresh.audit(aid)) == 1
    assert fresh.matrix(rid)[0]['mandatory_matched'] == 1
    assert len(fresh.candidates()) == 1
    assert (folder / 'workspace.json').exists()
    assert 'Password-One!123' not in (folder / 'workspace.json').read_text()


def test_owner_checks_and_failed_mutations_preserve_file(case):
    ws, user, other, rid, folder, snapshot = case
    cid = ws.scan('external-person'); aid = ws.source(cid, rid)
    before = (folder / 'workspace.json').read_bytes()
    foreign = Workspace(other)
    for call in (lambda: foreign.job(rid), lambda: foreign.application(aid),
                 lambda: foreign.add_note(aid, 'Wrong owner'), lambda: foreign.stage(aid, 'Hired')):
        with pytest.raises(ValueError): call()
    with pytest.raises(ValueError):
        ws.edit_job(rid, 'Invalid edit', 'Backend', 'Open', [{'skill_id': 99999, 'priority': 'Mandatory'}])
    assert before == (folder / 'workspace.json').read_bytes()
    assert foreign.applications() == []


def test_refresh_and_job_edits_invalidate_scores_without_erasing_work(case, monkeypatch):
    ws, _, _, rid, folder, _ = case
    cid = ws.scan('external-person'); aid = ws.source(cid, rid)
    ws.add_note(aid, 'Keep this')
    ws.scan('external-person')
    assert ws.application(aid)['readiness_score'] is None
    ws.refresh_scores(rid)
    assert ws.application(aid)['readiness_score'] is not None
    ws.edit_job(rid, 'Updated role', 'Backend', 'Open', [])
    assert ws.application(aid)['readiness_score'] is None
    assert ws.notes(aid)[0]['note_text'] == 'Keep this'
    with pytest.raises(ValueError): ws.delete_job(rid)
    before = (folder / 'workspace.json').read_bytes()
    class FailedClient:
        def scan(self, *args): raise ValueError('GitHub unavailable')
    monkeypatch.setattr(local, 'GitHubClient', FailedClient)
    with pytest.raises(ValueError): ws.scan('external-person')
    assert before == (folder / 'workspace.json').read_bytes()


def test_corrupt_local_file_is_not_overwritten(tmp_path):
    path = tmp_path / 'workspace.json'
    path.write_text('{broken json')
    with pytest.raises(ValueError, match='not been overwritten'):
        with Store(path).session(write=True): pass
    assert path.read_text() == '{broken json'

def test_duplicate_and_delete(case):
    ws, _, other, rid, folder, _ = case
    cid=ws.scan('external-person')
    aid=ws.source(cid,rid)
    for fields in [('My summary',None,None),(None,'Hello','Email text')]:
        did=ws.save_draft(aid,*fields)
        before=(folder/'workspace.json').read_bytes()
        with pytest.raises(ValueError,match='already saved'):
            ws.save_draft(aid,*(x.replace(' ','   ')+' ' if x else x for x in fields))
        with pytest.raises(ValueError,match='No changes'):
            ws.edit_draft(aid,did,*fields)
        with pytest.raises(ValueError):
            Workspace(other).delete_draft(aid,did)
        assert before==(folder/'workspace.json').read_bytes()
        second=ws.save_draft(aid,'Different',None,None)
        with pytest.raises(ValueError, match='already saved'):
            ws.edit_draft(aid,second,*fields)
        ws.delete_draft(aid,second)
        ws.delete_draft(aid,did)
        assert ws.drafts(aid)==[]
