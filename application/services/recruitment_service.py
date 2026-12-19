"""Application facade. UI calls services only; SQL and HTTP stay below it."""
import csv
import io
from datetime import datetime, timezone
from importlib import import_module
from application.config.settings import storage_backend

class _Repository:
    def __init__(self, name): self.name = name
    def __getattr__(self, attribute):
        return getattr(getattr(import_module('database.api'), self.name), attribute)

recruiter_repo = _Repository('recruiter_repo')
requisition_repo = _Repository('requisition_repo')
candidate_repo = _Repository('candidate_repo')
application_repo = _Repository('application_repo')
interview_repo = _Repository('interview_repo')

def database_health():
    return import_module('database.api').database_health()
from application.services.github_client import GitHubClient
from application.services.evidence_analyzer import analyze, classify
from application.services.metrics_engine import score, language_share
from application.services.ai_assistant import generate

STAGES=('Sourced','Shortlisted','Technical Review','Interview','Hired','Rejected')

def authenticate(email, password):
    if storage_backend() == 'local':
        from application.services.local_workspace import authenticate as local_authenticate
        return local_authenticate(email, password)
    return recruiter_repo.authenticate(email, password)

def register(name, email, password):
    if storage_backend() == 'local':
        from application.services.local_workspace import register as local_register
        return local_register(name, email, password)
    return recruiter_repo.register(name, email, password)

def analyze_snapshot(snapshot,job=None):
    if snapshot is None:raise ValueError('Candidate snapshot not found.')
    return dict(snapshot,languages=language_share(snapshot['repositories']),
                track=classify(snapshot['repositories']),
                indicator=score(snapshot['repositories'],job.get('skills',[]) if job else []))

def prepare_preview(snapshot, skills):
    from copy import deepcopy
    snapshot = deepcopy(snapshot)
    snapshot['profile']['last_synced_at'] = datetime.now(timezone.utc).replace(tzinfo=None)
    for index, repo in enumerate(snapshot['repositories']):
        repo['repo_id'] = -(index + 1)
        repo['evidence'] = analyze(snapshot['profile']['github_username'], repo, skills)
    return snapshot

class Workspace:
    storage = 'mysql'
    def __new__(cls, recruiter=None):
        if cls is Workspace and storage_backend() == 'local':
            from application.services.local_workspace import LocalWorkspace
            return LocalWorkspace(recruiter)
        return super().__new__(cls)
    def __init__(self,recruiter):self.recruiter=recruiter;self.owner=recruiter['recruiter_id']
    def skills(self):return requisition_repo.list_skills()
    def jobs(self,status=None):return requisition_repo.list_requisitions(self.owner,status)
    def job(self,req_id):
        job=requisition_repo.get(self.owner,req_id)
        if job is None:raise ValueError('Job not found.')
        return job
    def create_job(self,title,track,skills):return requisition_repo.create(self.owner,title,track,skills)
    def edit_job(self,req_id,title,track,status,skills):return requisition_repo.update(self.owner,req_id,title,track,status,skills)
    def delete_job(self,req_id):return requisition_repo.delete(self.owner,req_id)
    def candidates(self):return candidate_repo.list_candidates()
    def search(self,query):return GitHubClient().search(query)
    def preview(self, username, progress=None):
        return prepare_preview(GitHubClient().scan(username, progress), self.skills())

    def save_preview(self, snapshot):
        return candidate_repo.refresh_snapshot(snapshot['profile'], snapshot['repositories'])

    def scan(self,username,progress=None):
        snapshot=GitHubClient().scan(username,progress)
        skills=self.skills()
        for repo in snapshot['repositories']:repo['evidence']=analyze(snapshot['profile']['github_username'],repo,skills)
        candidate_id=candidate_repo.refresh_snapshot(snapshot['profile'],snapshot['repositories'])
        return candidate_id
    def analysis(self,candidate_id,req_id=None):
        return analyze_snapshot(candidate_repo.get_snapshot(candidate_id),self.job(req_id) if req_id else None)
    def applications(self,req_id=None,stage=None):return application_repo.list_applications(self.owner,req_id,stage)
    def application(self,app_id):
        row=application_repo.get(self.owner,app_id)
        if row is None:raise ValueError('Application not found.')
        return row
    def source(self,candidate_id,req_id):
        analysis=self.analysis(candidate_id,req_id)
        return application_repo.create(self.owner,req_id,candidate_id,analysis['indicator']['total'])
    def stage(self,app_id,stage):application_repo.update_stage(self.owner,app_id,stage)
    def restore(self,aid):return application_repo.restore(self.owner,aid)
    def delete_rejected(self,aid):return application_repo.delete_rejected(self.owner,aid)
    def interview(self,aid):return interview_repo.get(self.owner,aid)
    def save_interview(self,aid,rows,expected):
        from application.services.interviews import validate_questions
        return interview_repo.save(self.owner,aid,validate_questions(rows),expected)
    def delete_interview(self,aid,expected):return interview_repo.delete(self.owner,aid,expected)
    def notes(self,app_id):return application_repo.list_notes(self.owner,app_id)
    def add_note(self,app_id,text):return application_repo.add_note(self.owner,app_id,text)
    def audit(self,app_id):return application_repo.audit_history(self.owner,app_id)
    def drafts(self,app_id):return application_repo.list_drafts(self.owner,app_id)
    def edit_draft(self,app_id,draft_id,summary,subject,body):return application_repo.edit_draft(self.owner,app_id,draft_id,summary,subject,body)
    def draft(self,app_id,kind):
        app=self.application(app_id);job=self.job(app['req_id']);analysis=self.analysis(app['candidate_id'],app['req_id'])
        result=generate(analysis,job,kind)
        return result
    def save_draft(self,aid,summary,subject,body):
        return application_repo.save_draft(self.owner,aid,summary,subject,body)
    def delete_draft(self,aid,did):
        application_repo.delete_draft(self.owner,aid,did)
    def refresh_scores(self,req_id):
        for app in self.applications(req_id):
            application_repo.update_score(self.owner,app['app_id'],self.analysis(app['candidate_id'],req_id)['indicator']['total'])
    def matrix(self,req_id):return candidate_repo.evidence_matrix(self.owner,req_id)
    def health(self):
        row=database_health()
        return {'database':'MySQL '+row['version'],'mode':'Live'}

def export_applications(rows):
    buffer=io.StringIO();columns=['github_username','title','current_stage','readiness_score','updated_at']
    writer=csv.DictWriter(buffer,fieldnames=columns,extrasaction='ignore');writer.writeheader()
    for row in rows:
        # Protect spreadsheet programs when opening exported untrusted profile data.
        clean={k:("'"+str(row.get(k,'')) if str(row.get(k,''))[:1] in ('=','+','-','@') else row.get(k,'')) for k in columns}
        writer.writerow(clean)
    return buffer.getvalue()
