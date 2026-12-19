"""Real recruitment workflows persisted locally, independently of MySQL."""
from copy import deepcopy
from datetime import datetime, timezone
from functools import wraps
import hashlib
from application.services.local_auth import _email, _hash_password, _verify_password
from application.services.local_store import Store, next_id
from application.services.skill_catalog import SKILLS
from application.services.validation import _validate, _draft_fields, check_draft
from application.services.github_client import GitHubClient
from application.services.evidence_analyzer import analyze
from application.services.ai_assistant import generate

STAGES = ('Sourced', 'Shortlisted', 'Technical Review', 'Interview', 'Hired', 'Rejected')


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def public_user(row):
    return {k: row[k] for k in ('recruiter_id', 'full_name', 'email')}


def register(name, email, password):
    name = name.strip(); email = _email(email)
    if not name or len(name) > 150:
        raise ValueError('Name must contain 1–150 characters.')
    if not 10 <= len(password) <= 1024:
        raise ValueError('Password must contain 10–1024 characters.')
    encoded = _hash_password(password)
    with Store().session(write=True) as data:
        if any(r['email'] == email for r in data['recruiters'].values()):
            raise ValueError('This email is already registered.')
        rid = next_id(data, 'recruiter')
        row = dict(recruiter_id=rid, full_name=name, email=email, password_hash=encoded)
        data['recruiters'][str(rid)] = row
        return public_user(row)


def authenticate(email, password):
    if len(password) > 1024:
        return None
    try:
        email = _email(email)
    except ValueError:
        return None
    with Store().session() as data:
        row = next((r for r in data['recruiters'].values() if r['email'] == email), None)
        if row is None:
            hashlib.pbkdf2_hmac('sha256', password.encode(), b'githire-login-timing', 600_000)
            return None
        return public_user(row) if _verify_password(password, row['password_hash']) else None


def records(write=False):
    def decorate(function):
        @wraps(function)
        def wrapped(self, *args, **kwargs):
            with self.store.session(write=write) as data:
                return deepcopy(function(self, data, *args, **kwargs))
        return wrapped
    return decorate


class LocalWorkspace:
    storage = 'local'

    def __init__(self, recruiter, store=None):
        self.recruiter = recruiter
        self.owner = recruiter['recruiter_id']
        self.store = store or Store()

    def skills(self):
        return [dict(skill_id=i, skill_name=name, category=kind)
                for i, (name, kind) in enumerate(SKILLS, 1)]

    def _owned_job(self, data, rid):
        job = data['jobs'].get(str(rid))
        if job is None or job['recruiter_id'] != self.owner:
            raise ValueError('Job not found.')
        return job

    def _owned_application(self, data, aid):
        row = data['applications'].get(str(aid))
        if row is None:
            raise ValueError('Application not found.')
        self._owned_job(data, row['req_id'])
        return row

    def _requirements(self, title, track, status, skills):
        title, rows = _validate(title, track, status, skills)
        catalog = {s['skill_id']: s for s in self.skills()}
        if any(sid not in catalog for sid, _ in rows):
            raise ValueError('Unknown skill.')
        return title, [dict(catalog[sid], priority=priority) for sid, priority in rows]

    @records()
    def jobs(self, data, status=None):
        if status is not None and status not in ('Open', 'Closed'):
            raise ValueError('Invalid status.')
        rows = [dict(j, candidate_count=sum(a['req_id'] == j['req_id'] for a in data['applications'].values()))
                for j in data['jobs'].values() if j['recruiter_id'] == self.owner and (status is None or j['status'] == status)]
        return sorted(rows, key=lambda j: j['req_id'], reverse=True)

    @records()
    def job(self, data, rid):
        return self._owned_job(data, rid)

    @records(write=True)
    def create_job(self, data, title, track, skills):
        title, skills = self._requirements(title, track, 'Open', skills)
        rid = next_id(data, 'job')
        data['jobs'][str(rid)] = dict(req_id=rid, recruiter_id=self.owner, title=title,
            role_track=track, status='Open', created_at=now(), skills=skills)
        return rid

    @records(write=True)
    def edit_job(self, data, rid, title, track, status, skills):
        job = self._owned_job(data, rid)
        title, skills = self._requirements(title, track, status, skills)
        job.update(title=title, role_track=track, status=status, skills=skills)
        for app in data['applications'].values():
            if app['req_id'] == rid:
                app['readiness_score'] = None

    @records(write=True)
    def delete_job(self, data, rid):
        self._owned_job(data, rid)
        if any(a['req_id'] == rid for a in data['applications'].values()):
            raise ValueError('This job has applications. Close it to preserve its history.')
        del data['jobs'][str(rid)]

    @records()
    def candidates(self, data):
        return sorted([c['profile'] for c in data['candidates'].values()],
                      key=lambda c: c['last_synced_at'], reverse=True)

    def search(self, query):
        return GitHubClient().search(query)

    def preview(self, username, progress=None):
        from application.services.recruitment_service import prepare_preview
        return prepare_preview(GitHubClient().scan(username, progress), self.skills())

    def save_preview(self, snapshot):
        return self._save_snapshot(snapshot)

    def scan(self, username, progress=None):
        # A failed HTTP scan never opens a write transaction or erases saved work.
        snapshot = GitHubClient().scan(username, progress)
        catalog = self.skills()
        for repo in snapshot['repositories']:
            repo['evidence'] = analyze(snapshot['profile']['github_username'], repo, catalog)
        return self._save_snapshot(snapshot)

    @records(write=True)
    def _save_snapshot(self, data, snapshot):
        profile = deepcopy(snapshot['profile'])
        profile['github_username'] = profile['github_username'].lower()
        existing = next((c for c in data['candidates'].values()
                         if c['profile']['github_username'] == profile['github_username']), None)
        cid = existing['profile']['candidate_id'] if existing else next_id(data, 'candidate')
        profile.update(candidate_id=cid, last_synced_at=now())
        catalog = {s['skill_id']: s for s in self.skills()}
        repos = []
        for incoming in snapshot['repositories']:
            repo = {k: deepcopy(incoming.get(k)) for k in ('github_repo_id', 'repo_name', 'html_url',
                    'default_branch', 'stars_count', 'forks_count', 'last_pushed_at', 'created_at')}
            repo.update(repo_id=next_id(data, 'repository'), candidate_id=cid,
                        languages=deepcopy(incoming.get('languages', [])), evidence=[])
            for evidence in incoming.get('evidence', []):
                skill = catalog.get(evidence['skill_id'])
                if skill is None:
                    raise ValueError('Unknown skill in repository evidence.')
                repo['evidence'].append(dict(evidence, **{k: skill[k] for k in ('skill_name', 'category')},
                    evidence_id=next_id(data, 'evidence'), repo_id=repo['repo_id']))
            repos.append(repo)
        data['candidates'][str(cid)] = dict(profile=profile, repositories=repos)
        for app in data['applications'].values():
            if app['candidate_id'] == cid:
                app['readiness_score'] = None
        return cid

    @records()
    def analysis(self, data, cid, req_id=None):
        from application.services.recruitment_service import analyze_snapshot
        candidate = data['candidates'].get(str(cid))
        if candidate is None:
            raise ValueError('Candidate not found.')
        return analyze_snapshot(candidate, self.job(req_id) if req_id else None)

    @records()
    def applications(self, data, req_id=None, stage=None):
        if req_id is not None:
            self._owned_job(data, req_id)
        if stage is not None and stage not in STAGES:
            raise ValueError('Invalid pipeline stage.')
        result = []
        for app in data['applications'].values():
            job = data['jobs'][str(app['req_id'])]
            if job['recruiter_id'] != self.owner or (req_id is not None and app['req_id'] != req_id) or (stage and app['current_stage'] != stage):
                continue
            profile = data['candidates'][str(app['candidate_id'])]['profile']
            result.append(dict(app, github_username=profile['github_username'], display_name=profile.get('display_name'),
                last_synced_at=profile['last_synced_at'], title=job['title'], role_track=job['role_track']))
        return sorted(result, key=lambda a: (a['updated_at'], a['app_id']), reverse=True)

    @records()
    def application(self, data, aid):
        self._owned_application(data, aid)
        return next(a for a in self.applications() if a['app_id'] == aid)

    @records(write=True)
    def source(self, data, cid, rid):
        if self._owned_job(data, rid)['status'] != 'Open':
            raise ValueError('Reopen this job before adding candidates.')
        for row in data['applications'].values():
            if row['candidate_id'] == cid and row['req_id'] == rid:
                return row['app_id']
        value = self.analysis(cid, rid)['indicator']['total']
        aid = next_id(data, 'application')
        data['applications'][str(aid)] = dict(app_id=aid, candidate_id=cid, req_id=rid,
            current_stage='Sourced', readiness_score=value, updated_at=now())
        return aid

    @records(write=True)
    def stage(self, data, aid, stage):
        app = self._owned_application(data, aid)
        if stage not in STAGES:
            raise ValueError('Invalid pipeline stage.')
        if app['current_stage'] != stage:
            log = dict(log_id=next_id(data, 'audit'), app_id=aid,
                       old_stage=app['current_stage'], new_stage=stage, changed_at=now())
            data['audits'].setdefault(str(aid), []).append(log)
            app.update(current_stage=stage, updated_at=now())

    @records(write=True)
    def restore(self, data, aid):
        app = self._owned_application(data, aid)
        if app['current_stage'] != 'Rejected':
            raise ValueError('Only rejected applications can be restored.')
        prior = next((r['old_stage'] for r in reversed(data['audits'].get(str(aid), []))
                      if r['new_stage'] == 'Rejected' and r['old_stage'] in STAGES[:-1]), 'Sourced')
        self.stage(aid, prior)
        return prior

    @records(write=True)
    def delete_rejected(self, data, aid):
        app = self._owned_application(data, aid)
        if app['current_stage'] != 'Rejected':
            raise ValueError('Only rejected applications can be permanently deleted.')
        cid = app['candidate_id']
        del data['applications'][str(aid)]
        for name in ('notes', 'audits', 'drafts', 'interviews'):
            data.get(name, {}).pop(str(aid), None)
        if not any(a['candidate_id'] == cid for a in data['applications'].values()):
            data['candidates'].pop(str(cid), None)

    @records()
    def interview(self, data, aid):
        self._owned_application(data, aid)
        return data.get('interviews', {}).get(str(aid))

    @records(write=True)
    def save_interview(self, data, aid, rows, expected):
        from application.services.interviews import validate_questions, canonical
        if self._owned_application(data, aid)['current_stage'] != 'Interview':
            raise ValueError('Move the application to Interview before saving questions.')
        rows = validate_questions(rows)
        packs = data.setdefault('interviews', {})
        current = packs.get(str(aid))
        if canonical(current) != canonical(expected):
            raise ValueError('Saved questions changed. Reopen the editor before saving.')
        if canonical(current) == canonical(rows):
            raise ValueError('These questions are already saved.')
        packs[str(aid)] = rows

    @records(write=True)
    def delete_interview(self, data, aid, expected):
        from application.services.interviews import canonical
        self._owned_application(data, aid)
        packs = data.get('interviews', {})
        if canonical(packs.get(str(aid))) != canonical(expected):
            raise ValueError('Saved questions changed. Reopen the editor before deleting.')
        packs.pop(str(aid), None)

    @records()
    def notes(self, data, aid):
        self._owned_application(data, aid)
        return list(reversed(data['notes'].get(str(aid), [])))

    @records(write=True)
    def add_note(self, data, aid, text):
        self._owned_application(data, aid)
        text = text.strip()
        if not text or len(text.encode('utf-8')) > 65535:
            raise ValueError('Note must be nonempty and at most 65,535 UTF-8 bytes.')
        nid = next_id(data, 'note')
        data['notes'].setdefault(str(aid), []).append(dict(note_id=nid, app_id=aid,
            note_text=text, created_at=now(), full_name=self.recruiter['full_name']))
        return nid

    @records()
    def audit(self, data, aid):
        self._owned_application(data, aid)
        return data['audits'].get(str(aid), [])

    @records()
    def drafts(self, data, aid):
        self._owned_application(data, aid)
        return list(reversed(data['drafts'].get(str(aid), [])))

    def draft(self, aid, kind):
        app = self.application(aid)
        result = generate(self.analysis(app['candidate_id'], app['req_id']), self.job(app['req_id']), kind)
        return result

    @records(write=True)
    def save_draft(self, data, aid, summary, subject, body):
        self._owned_application(data, aid)
        rows = data['drafts'].setdefault(str(aid), [])
        fields = _draft_fields(summary, subject, body)
        check_draft(rows, fields)
        did = next_id(data, 'draft')
        rows.append(dict(draft_id=did, app_id=aid, generated_at=now(),
                         candidate_summary=fields[0], email_subject=fields[1], email_body=fields[2]))
        return did

    @records(write=True)
    def edit_draft(self, data, aid, did, summary, subject, body):
        self._owned_application(data, aid)
        rows = data['drafts'].get(str(aid), [])
        fields = _draft_fields(summary, subject, body)
        for draft in rows:
            if draft['draft_id'] == did:
                check_draft(rows, fields, did)
                draft.update(candidate_summary=fields[0], email_subject=fields[1], email_body=fields[2])
                return
        raise ValueError('Draft not found.')

    @records(write=True)
    def delete_draft(self, data, aid, did):
        self._owned_application(data, aid)
        rows = data['drafts'].get(str(aid), [])
        for i, row in enumerate(rows):
            if row['draft_id'] == did:
                rows.pop(i)
                return
        raise ValueError('Draft not found.')

    @records(write=True)
    def refresh_scores(self, data, rid):
        self._owned_job(data, rid)
        for app in data['applications'].values():
            if app['req_id'] == rid:
                app['readiness_score'] = self.analysis(app['candidate_id'], rid)['indicator']['total']

    def matrix(self, rid):
        result = []
        for app in self.applications(rid):
            indicator = self.analysis(app['candidate_id'], rid)['indicator']
            row = dict(app_id=app['app_id'], candidate_id=app['candidate_id'], req_id=rid,
                       github_username=app['github_username'], display_name=app['display_name'])
            for key, priority in [('mandatory', 'Mandatory'), ('preferred', 'Preferred')]:
                row[key + '_total'] = sum(s['priority'] == priority for s in self.job(rid)['skills'])
                row[key + '_matched'] = sum(s['priority'] == priority for s in indicator['matched'])
            result.append(row)
        return result

    def health(self):
        return {'database': 'Local JSON files', 'mode': 'Local'}
