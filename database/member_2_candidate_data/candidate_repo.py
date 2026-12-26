"""Persist normalized snapshots only; GitHub parsing belongs in application.services.

Snapshot contract:
 profile: github_username, display_name?, bio?, location?, public_repos, followers.
 repositories: list of github_repo_id, repo_name, html_url, default_branch,
 stars_count, forks_count, last_pushed_at?, created_at?, languages and evidence.
 languages: list of {language_name, byte_count}.
 evidence: list of {skill_id, artifact_type, file_path, github_file_url}.
 All timestamps are UTC datetime objects or 'YYYY-MM-DD HH:MM:SS' strings.
 Pass only successfully collected complete snapshots. [] deliberately clears old
 repositories; it must never be used as a substitute for a failed API request.
"""
from datetime import datetime, timezone
import json
import re
from database.member_4_integration.connection import connection, dict_cursor, fetch_all, fetch_one

_ARTIFACTS = {'Manifest','Route','Component','Test','Config'}

def _text(value, label: str, limit: int, required: bool = True):
    if value is None and not required:
        return None
    if not isinstance(value,str) or (required and not value.strip()) or len(value) > limit:
        raise ValueError(f"Invalid {label}; maximum length is {limit}.")
    return value

def _nonnegative(value, label: str, maximum: int = 2_147_483_647) -> int:
    if isinstance(value,bool) or not isinstance(value,int) or not 0 <= value <= maximum:
        raise ValueError(f"{label} must be a nonnegative integer within range.")
    return value

def _timestamp(value):
    if value is None:
        return None
    if isinstance(value,datetime):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(value,str):
        return datetime.strptime(value,'%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d %H:%M:%S')
    raise ValueError("Timestamps must be UTC datetimes or YYYY-MM-DD HH:MM:SS strings.")

def _validated_snapshot(profile: dict, repositories: list[dict]) -> tuple:
    username = profile['github_username'].strip().lower()
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?',username) or '--' in username:
        raise ValueError("Invalid GitHub username.")
    if not isinstance(repositories,list):
        raise ValueError("Repositories must be a list.")
    cleaned, ids = [], set()
    for repo in repositories:
        rid = _nonnegative(repo['github_repo_id'],'GitHub repository ID',9_223_372_036_854_775_807)
        if rid == 0 or rid in ids:
            raise ValueError("Repository IDs must be positive and unique within a snapshot.")
        ids.add(rid)
        item = {
            'github_repo_id':rid,
            'repo_name':_text(repo['repo_name'],'repository name',255),
            'html_url':_text(repo['html_url'],'repository URL',2048),
            'default_branch':_text(repo['default_branch'],'default branch',255),
            'stars_count':_nonnegative(repo.get('stars_count',0),'stars'),
            'forks_count':_nonnegative(repo.get('forks_count',0),'forks'),
            'last_pushed_at':_timestamp(repo.get('last_pushed_at')),
            'created_at':_timestamp(repo.get('created_at')),
            'languages':[], 'evidence':[],
        }
        names = set()
        for language in repo.get('languages',[]):
            name = _text(language['language_name'],'language name',100)
            if name.casefold() in names:
                raise ValueError("Duplicate language in repository.")
            names.add(name.casefold())
            item['languages'].append({'language_name':name,'byte_count':_nonnegative(language['byte_count'],'language bytes',9_223_372_036_854_775_807)})
        seen = set()
        for evidence in repo.get('evidence',[]):
            sid = _nonnegative(evidence['skill_id'],'skill ID')
            kind = evidence['artifact_type']
            if sid < 1 or kind not in _ARTIFACTS:
                raise ValueError("Invalid evidence skill or artifact type.")
            path = _text(evidence['file_path'],'file path',2048)
            url = _text(evidence['github_file_url'],'source URL',4096)
            key = (sid,kind,path)
            if key not in seen:
                item['evidence'].append({'skill_id':sid,'artifact_type':kind,'file_path':path,'github_file_url':url})
                seen.add(key)
        cleaned.append(item)
    return (username,_text(profile.get('display_name'),'display name',255,False),
            _text(profile.get('bio'),'bio',16000,False),
            _text(profile.get('location'),'location',255,False),
            _nonnegative(profile.get('public_repos',0),'public repositories'),
            _nonnegative(profile.get('followers',0),'followers'),
            json.dumps(cleaned,ensure_ascii=False),0)

def refresh_snapshot(profile: dict, repositories: list[dict]) -> int:
    args = _validated_snapshot(profile,repositories)
    with connection() as conn:
        # A plain cursor returns positional OUT arguments. Dictionary cursors
        # return a mapping for callproc on some Connector/Python versions.
        cur = conn.cursor()
        try:
            result = cur.callproc('sp_refresh_candidate_snapshot',args)
            # This procedure has no result-producing SELECTs; only SELECT INTO.
            return int(result[-1])
        finally:
            cur.close()

def get_by_username(username: str) -> dict | None:
    return fetch_one("SELECT * FROM candidates WHERE github_username=%s", (username.strip().lower(),))

def get(candidate_id: int) -> dict | None:
    return fetch_one("SELECT * FROM candidates WHERE candidate_id=%s", (candidate_id,))

def list_candidates() -> list[dict]:
    """Shared public GitHub snapshots; private notes are never included."""
    return fetch_all("SELECT candidate_id,github_username,display_name,location,last_synced_at FROM candidates ORDER BY last_synced_at DESC,candidate_id DESC")

def get_snapshot(candidate_id: int) -> dict | None:
    # A single repeatable-read transaction ensures evidence and repositories come
    # from one snapshot, even if another recruiter refreshes this candidate.
    with connection() as conn:
        conn.start_transaction(isolation_level='REPEATABLE READ', readonly=True)
        with dict_cursor(conn) as cur:
            cur.execute("SELECT * FROM candidates WHERE candidate_id=%s", (candidate_id,))
            profile = cur.fetchone()
            if profile is None:
                return None
            cur.execute("SELECT * FROM repositories WHERE candidate_id=%s ORDER BY last_pushed_at DESC,repo_id", (candidate_id,))
            repos = cur.fetchall()
            cur.execute("SELECT l.* FROM repo_languages l JOIN repositories r ON r.repo_id=l.repo_id WHERE r.candidate_id=%s ORDER BY l.repo_id,l.language_name", (candidate_id,))
            languages = cur.fetchall()
            # Older installations keep the path on each detection.
            cur.execute("SELECT * FROM detected_evidence LIMIT 0")
            normalized = 'file_id' in cur.column_names
            cur.fetchall()
            if normalized:
                cur.execute("""SELECT e.evidence_id,f.repo_id,e.skill_id,e.artifact_type,
                    f.file_path,f.github_file_url,s.skill_name,s.category
                    FROM detected_evidence e JOIN evidence_files f ON e.file_id=f.file_id
                    JOIN skills_catalog s ON s.skill_id=e.skill_id
                    JOIN repositories r ON r.repo_id=f.repo_id
                    WHERE r.candidate_id=%s ORDER BY f.repo_id,e.evidence_id""",(candidate_id,))
            else:
                cur.execute("SELECT e.*,s.skill_name,s.category FROM detected_evidence e JOIN skills_catalog s ON s.skill_id=e.skill_id JOIN repositories r ON r.repo_id=e.repo_id WHERE r.candidate_id=%s ORDER BY e.repo_id,e.evidence_id", (candidate_id,))
            evidence = cur.fetchall()
            by_id = {r['repo_id']:dict(r,languages=[],evidence=[]) for r in repos}
            for row in languages:
                by_id[row['repo_id']]['languages'].append(row)
            for row in evidence:
                by_id[row['repo_id']]['evidence'].append(row)
            return {'profile':profile,'repositories':list(by_id.values())}

def language_summary(candidate_id: int) -> list[dict]:
    return fetch_all("SELECT * FROM vw_candidate_language_summary WHERE candidate_id=%s ORDER BY total_bytes DESC,language_name", (candidate_id,))

def evidence_matrix(recruiter_id: int, req_id: int) -> list[dict]:
    return fetch_all("SELECT m.*,c.github_username,c.display_name FROM vw_requisition_evidence_matrix m JOIN candidates c ON c.candidate_id=m.candidate_id JOIN job_requisitions j ON j.req_id=m.req_id WHERE m.req_id=%s AND j.recruiter_id=%s ORDER BY c.github_username", (req_id,recruiter_id))
