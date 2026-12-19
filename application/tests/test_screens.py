from pathlib import Path
from unittest.mock import patch, Mock
from streamlit.testing.v1 import AppTest
from application.services.local_workspace import LocalWorkspace
from application.services.local_store import Store

def screen(ws,page):
    ui=AppTest.from_file(str(Path(__file__).parents[1]/'ui'/f'page_{page}.py'),default_timeout=20)
    ui.session_state['workspace']=ws
    ui.run()
    check(ui)
    return ui

def check(ui):
    assert not ui.exception and not ui.error, (ui.exception,ui.error)

def button(ui,label):
    return next(b for b in ui.button if b.label==label)

def test_screens(tmp_path):
    ws=LocalWorkspace(dict(recruiter_id=1,full_name='Test'),Store(tmp_path/'test.json'))
    screen(ws,'overview')
    ui=screen(ws,'requisitions')
    ui.text_input[0].set_value('Backend developer')
    button(ui,'Create opportunity').click().run()
    check(ui)
    rid=ws.jobs()[0]['req_id']
    for name in ['one','two']:
        cid=ws.save_preview({'profile':{'github_username':name,'display_name':name,'public_repos':0},'repositories':[]})
        aid=ws.source(cid,rid)
    screen(ws,'compare_pipeline')
    with patch('application.config.settings.get_settings',return_value=Mock(ai_api_key='test',ai_provider='google',ai_model='test')),patch('application.services.local_workspace.generate',return_value={'candidate_summary':'First'}):
        ui=screen(ws,'outreach')
        button(ui,'Generate candidate summary').click().run()
        check(ui)
        assert ui.text_area[0].value=='First' and not ws.drafts(aid)
        button(ui,'Save draft').click().run()
        check(ui)
        assert len(ws.drafts(aid))==1
        assert button(ui,'Save changes').disabled
        ui.text_area[0].set_value('Edited').run()
        button(ui,'Save changes').click().run()
        check(ui)
        assert ws.drafts(aid)[0]['candidate_summary']=='Edited'
        ui.selectbox[-1].select(0).run()
        ui.text_area[0].set_value(' Edited ').run()
        assert button(ui,'Save draft').disabled
        button(ui,'Discard').click().run()
        assert not ui.text_area[0].value
        ui.radio[0].set_value('Email').run()
        next(w for w in ui.text_input if w.label=='Subject').set_value('Meeting')
        ui.text_area[0].set_value('Hello').run()
        button(ui,'Save draft').click().run()
        check(ui)
        assert len(ws.drafts(aid))==2
        button(ui,'Confirm deletion').click().run()
        check(ui)
        assert len(ws.drafts(aid))==1

