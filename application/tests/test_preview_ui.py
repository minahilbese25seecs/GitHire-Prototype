from pathlib import Path
from streamlit.testing.v1 import AppTest
from application.services.local_workspace import LocalWorkspace
from application.services.local_store import Store
from unittest.mock import patch


def test_analyze_preview_discard_and_save(tmp_path):
    ws=LocalWorkspace({'recruiter_id':1},Store(tmp_path/'workspace.json'))
    snapshot={'profile':{'github_username':'someone','display_name':'Someone','public_repos':0,'followers':0},'repositories':[]}
    page=Path(__file__).resolve().parents[1]/'ui/page_candidate_scan.py'
    app=AppTest.from_file(str(page),default_timeout=20)
    app.session_state['workspace']=ws
    app.run()
    app.text_input(key='scan_username').set_value('someone')
    with patch('application.services.local_workspace.GitHubClient') as client:
        client.return_value.scan.return_value=snapshot
        next(b for b in app.button if b.label=='Analyze profile').click().run()
    assert not app.exception
    assert ws.candidates()==[]
    assert app.button(key='save_preview')
    app.button(key='discard_preview').click().run()
    assert not app.exception
    assert ws.candidates()==[]
    with patch('application.services.local_workspace.GitHubClient') as client:
        client.return_value.scan.return_value=snapshot
        next(b for b in app.button if b.label=='Analyze profile').click().run()
    app.button(key='save_preview').click().run()
    assert not app.exception
    assert len(ws.candidates())==1
    assert ws.applications()==[]
