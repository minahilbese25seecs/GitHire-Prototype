"""Owned job CRUD and atomic replacement of requirement sets."""
from database.member_4_integration.connection import (
    transaction, dict_cursor, fetch_all, fetch_one, require_requisition,
)

ROLE_TRACKS = ('Frontend', 'Backend', 'Full-Stack')
PRIORITIES = ('Mandatory', 'Preferred')

def list_skills() -> list[dict]:
    return fetch_all("SELECT skill_id,skill_name,category FROM skills_catalog ORDER BY category,skill_name")

def _validate(title: str, role_track: str, status: str, skills: list[dict]) -> tuple[str, list[tuple]]:
    title = title.strip()
    if not title or len(title) > 200:
        raise ValueError("Job title must contain 1–200 characters.")
    if role_track not in ROLE_TRACKS or status not in ('Open','Closed'):
        raise ValueError("Invalid role track or requisition status.")
    rows, seen = [], set()
    for skill in skills:
        skill_id, priority = skill['skill_id'], skill['priority']
        if isinstance(skill_id, bool) or not isinstance(skill_id, int) or skill_id < 1:
            raise ValueError("Skill IDs must be positive integers.")
        if priority not in PRIORITIES or skill_id in seen:
            raise ValueError("Each skill must occur once with a valid priority.")
        rows.append((skill_id, priority))
        seen.add(skill_id)
    return title, rows

def _replace_skills(cur, req_id: int, skills: list[tuple]) -> None:
    cur.execute("DELETE FROM requisition_skills WHERE req_id=%s", (req_id,))
    if skills:
        cur.executemany("INSERT INTO requisition_skills (req_id,skill_id,priority) VALUES (%s,%s,%s)", [(req_id, sid, priority) for sid, priority in skills])

def create(recruiter_id: int, title: str, role_track: str, skills: list[dict]) -> int:
    title, rows = _validate(title, role_track, 'Open', skills)
    with transaction() as conn, dict_cursor(conn) as cur:
        cur.execute("INSERT INTO job_requisitions (recruiter_id,title,role_track) VALUES (%s,%s,%s)", (recruiter_id,title,role_track))
        req_id = cur.lastrowid
        _replace_skills(cur, req_id, rows)
        return req_id

def list_requisitions(recruiter_id: int, status: str | None = None) -> list[dict]:
    if status is not None and status not in ('Open','Closed'):
        raise ValueError("Invalid status.")
    return fetch_all("SELECT j.*,COUNT(a.app_id) AS candidate_count FROM job_requisitions j LEFT JOIN applications a ON a.req_id=j.req_id WHERE j.recruiter_id=%s AND (%s IS NULL OR j.status=%s) GROUP BY j.req_id ORDER BY j.created_at DESC,j.req_id DESC", (recruiter_id,status,status))

def get(recruiter_id: int, req_id: int) -> dict | None:
    row = fetch_one("SELECT * FROM job_requisitions WHERE req_id=%s AND recruiter_id=%s", (req_id,recruiter_id))
    if row is not None:
        row['skills'] = fetch_all("SELECT s.skill_id,s.skill_name,s.category,rs.priority FROM requisition_skills rs JOIN skills_catalog s ON s.skill_id=rs.skill_id JOIN job_requisitions j ON j.req_id=rs.req_id WHERE rs.req_id=%s AND j.recruiter_id=%s ORDER BY rs.priority,s.skill_name", (req_id,recruiter_id))
    return row

def update(recruiter_id: int, req_id: int, title: str, role_track: str, status: str, skills: list[dict]) -> None:
    title, rows = _validate(title,role_track,status,skills)
    with transaction() as conn, dict_cursor(conn) as cur:
        require_requisition(cur,recruiter_id,req_id)
        cur.execute("UPDATE job_requisitions SET title=%s,role_track=%s,status=%s WHERE req_id=%s", (title,role_track,status,req_id))
        _replace_skills(cur,req_id,rows)
        cur.execute("UPDATE applications SET readiness_score=NULL WHERE req_id=%s", (req_id,))

def delete(recruiter_id: int, req_id: int) -> None:
    """Delete an empty job; preserve existing applications/audits by closing it instead."""
    with transaction() as conn, dict_cursor(conn) as cur:
        require_requisition(cur,recruiter_id,req_id)
        cur.execute("SELECT app_id FROM applications WHERE req_id=%s LIMIT 1", (req_id,))
        if cur.fetchone() is not None:
            raise ValueError("This job has applications. Close it to preserve its history.")
        cur.execute("DELETE FROM job_requisitions WHERE req_id=%s", (req_id,))
