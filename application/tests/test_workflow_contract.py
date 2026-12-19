import pytest
from application.tests.fixtures.workspace import FixtureWorkspace
from application.services.recruitment_service import export_applications

def test_source_stage_note_draft_roundtrip():
    w=FixtureWorkspace();aid=w.source(1,2)
    w.stage(aid,'Interview');w.stage(aid,'Interview');w.add_note(aid,'Check API design')
    assert len(w.audit(aid))==1 and len(w.notes(aid))==1
    w.save_draft(aid,'Preview',None,None);d=w.drafts(aid)[0]
    w.edit_draft(aid,d['draft_id'],'Reviewed summary',None,None)
    assert w.drafts(aid)[0]['candidate_summary']=='Reviewed summary'

def test_job_edit_invalidates_indicator_and_delete_protection():
    w=FixtureWorkspace();j=w.job(1)
    w.edit_job(1,j['title'],'Frontend','Open',[])
    assert all(a['readiness_score'] is None for a in w.applications(1))
    w.refresh_scores(1)
    assert all(a['readiness_score'] is not None for a in w.applications(1))
    with pytest.raises(ValueError):w.delete_job(1)

def test_csv_formula_injection_protection():
    text=export_applications([{'github_username':'=DANGEROUS()','title':'+bad','current_stage':'Sourced','readiness_score':1}])
    assert "'=DANGEROUS()" in text and "'+bad" in text
