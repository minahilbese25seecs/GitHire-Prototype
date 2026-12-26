"""Recruiter-scoped application workflow, notes, audit history and editable drafts."""
from decimal import Decimal, InvalidOperation
from database.member_4_integration.connection import (
    transaction, dict_cursor, fetch_all, fetch_one,
    require_requisition, require_application,
)

STAGES = ('Sourced','Shortlisted','Technical Review','Interview','Hired','Rejected')

def _score(value) -> Decimal | None:
    if value is None:
        return None
    try:
        score = Decimal(str(value))
    except (InvalidOperation,ValueError) as exc:
        raise ValueError("Score must be between 0 and 10.") from exc
    if not score.is_finite() or not Decimal('0') <= score <= Decimal('10'):
        raise ValueError("Score must be between 0 and 10.")
    return score.quantize(Decimal('0.01'))

def create(recruiter_id: int, req_id: int, candidate_id: int, readiness_score=None) -> int:
    score = _score(readiness_score)
    with transaction() as conn, dict_cursor(conn) as cur:
        job = require_requisition(cur,recruiter_id,req_id)
        if job['status'] != 'Open':
            raise ValueError("Reopen this requisition before adding candidates.")
        # Idempotent sourcing never resets the stage, notes, drafts or score.
        cur.execute("INSERT INTO applications (candidate_id,req_id,readiness_score) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE app_id=LAST_INSERT_ID(app_id)", (candidate_id,req_id,score))
        # Connector versions can report lastrowid=0 for a no-op duplicate.
        cur.execute("SELECT app_id FROM applications WHERE candidate_id=%s AND req_id=%s", (candidate_id,req_id))
        return cur.fetchone()['app_id']

def get(recruiter_id: int, app_id: int) -> dict | None:
    return fetch_one("SELECT a.*,c.github_username,c.display_name,j.title,j.role_track FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id JOIN candidates c ON c.candidate_id=a.candidate_id WHERE a.app_id=%s AND j.recruiter_id=%s", (app_id,recruiter_id))

def list_applications(recruiter_id: int, req_id: int | None = None, stage: str | None = None) -> list[dict]:
    if stage is not None and stage not in STAGES:
        raise ValueError("Invalid pipeline stage.")
    return fetch_all("SELECT a.*,c.github_username,c.display_name,c.last_synced_at,j.title,j.role_track FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id JOIN candidates c ON c.candidate_id=a.candidate_id WHERE j.recruiter_id=%s AND (%s IS NULL OR a.req_id=%s) AND (%s IS NULL OR a.current_stage=%s) ORDER BY a.updated_at DESC,a.app_id DESC", (recruiter_id,req_id,req_id,stage,stage))

def update_stage(recruiter_id: int, app_id: int, stage: str) -> None:
    if stage not in STAGES:
        raise ValueError("Invalid pipeline stage.")
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        cur.execute("UPDATE applications SET current_stage=%s WHERE app_id=%s", (stage,app_id))
        # The database trigger records actual changes within this transaction.

def update_score(recruiter_id: int, app_id: int, value) -> None:
    score = _score(value)
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        cur.execute("UPDATE applications SET readiness_score=%s WHERE app_id=%s", (score,app_id))

def delete(recruiter_id: int, app_id: int) -> None:
    """Explicit permanent deletion; its notes, audit log and drafts cascade."""
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        cur.execute("DELETE FROM applications WHERE app_id=%s", (app_id,))

def add_note(recruiter_id: int, app_id: int, note_text: str) -> int:
    note = note_text.strip()
    if not note or len(note.encode('utf-8')) > 65535:
        raise ValueError("Note must be nonempty and at most 65,535 UTF-8 bytes.")
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        cur.execute("INSERT INTO recruiter_notes (app_id,recruiter_id,note_text) VALUES (%s,%s,%s)", (app_id,recruiter_id,note))
        return cur.lastrowid

def list_notes(recruiter_id: int, app_id: int) -> list[dict]:
    return fetch_all("SELECT n.note_id,n.app_id,n.note_text,n.created_at,r.full_name FROM recruiter_notes n JOIN recruiters r ON r.recruiter_id=n.recruiter_id JOIN applications a ON a.app_id=n.app_id JOIN job_requisitions j ON j.req_id=a.req_id WHERE n.app_id=%s AND j.recruiter_id=%s ORDER BY n.created_at DESC,n.note_id DESC", (app_id,recruiter_id))

def audit_history(recruiter_id: int, app_id: int) -> list[dict]:
    return fetch_all("SELECT l.* FROM stage_audit_log l JOIN applications a ON a.app_id=l.app_id JOIN job_requisitions j ON j.req_id=a.req_id WHERE l.app_id=%s AND j.recruiter_id=%s ORDER BY l.changed_at,l.log_id", (app_id,recruiter_id))


def draft_key(summary, subject, body):
    """Ignore whitespace differences while preserving case and punctuation."""
    return tuple(" ".join((value or "").split()) for value in (summary, subject, body))


def check_draft(rows, fields, editing=None):
    key = draft_key(*fields)
    for row in rows:
        old = draft_key(row.get("candidate_summary"), row.get("email_subject"), row.get("email_body"))
        if old == key:
            if editing == row["draft_id"]:
                raise ValueError("No changes to save.")
            raise ValueError("This draft is already saved for this application.")

def _draft_fields(summary, subject, body) -> tuple:
    if all(value is None or not value.strip() for value in (summary,subject,body)):
        raise ValueError("A draft must contain a summary, subject or body.")
    for value in (summary,body):
        if value is not None and len(value.encode('utf-8')) > 65535:
            raise ValueError("Draft text exceeds MySQL TEXT capacity.")
    if subject is not None and (len(subject) > 255 or '\n' in subject or '\r' in subject):
        raise ValueError("Subject must be one line with at most 255 characters.")
    if (subject or "").strip() and not (body or "").strip():
        raise ValueError("Enter an email body.")
    return tuple((v or "").strip() or None for v in (summary,subject,body))

def _locked_drafts(cur, app_id):
    # require_application already locks the parent, including for the first insert.
    cur.execute("SELECT draft_id,candidate_summary,email_subject,email_body FROM ai_drafts WHERE app_id=%s FOR UPDATE", (app_id,))
    return cur.fetchall()


def delete_draft(recruiter_id, app_id, draft_id):
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur, recruiter_id, app_id)
        cur.execute("DELETE FROM ai_drafts WHERE app_id=%s AND draft_id=%s", (app_id, draft_id))
        if not cur.rowcount:
            raise ValueError("Draft no longer exists.")


def save_draft(recruiter_id: int, app_id: int, candidate_summary: str | None = None, email_subject: str | None = None, email_body: str | None = None) -> int:
    fields = _draft_fields(candidate_summary,email_subject,email_body)
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        check_draft(_locked_drafts(cur, app_id), fields)
        cur.execute("INSERT INTO ai_drafts (app_id,candidate_summary,email_subject,email_body) VALUES (%s,%s,%s,%s)", (app_id,*fields))
        return cur.lastrowid

def edit_draft(recruiter_id: int, app_id: int, draft_id: int, candidate_summary: str | None, email_subject: str | None, email_body: str | None) -> None:
    fields = _draft_fields(candidate_summary,email_subject,email_body)
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,recruiter_id,app_id)
        cur.execute("SELECT draft_id FROM ai_drafts WHERE draft_id=%s AND app_id=%s FOR UPDATE", (draft_id,app_id))
        if cur.fetchone() is None:
            from database.member_4_integration.connection import RecordNotFoundError
            raise RecordNotFoundError("Draft not found.")
        check_draft(_locked_drafts(cur, app_id), fields, draft_id)
        cur.execute("UPDATE ai_drafts SET candidate_summary=%s,email_subject=%s,email_body=%s WHERE draft_id=%s AND app_id=%s", (*fields,draft_id,app_id))

def list_drafts(recruiter_id: int, app_id: int) -> list[dict]:
    return fetch_all("SELECT d.* FROM ai_drafts d JOIN applications a ON a.app_id=d.app_id JOIN job_requisitions j ON j.req_id=a.req_id WHERE d.app_id=%s AND j.recruiter_id=%s ORDER BY d.generated_at DESC,d.draft_id DESC", (app_id,recruiter_id))

def pipeline_counts(recruiter_id: int, req_id: int) -> dict:
    rows = fetch_all("SELECT a.current_stage,COUNT(*) AS total FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id WHERE a.req_id=%s AND j.recruiter_id=%s GROUP BY a.current_stage", (req_id,recruiter_id))
    result = dict.fromkeys(STAGES,0)
    result.update({r['current_stage']:r['total'] for r in rows})
    return result


def restore(recruiter_id, app_id):
    with transaction() as conn, dict_cursor(conn) as cur:
        app = require_application(cur,recruiter_id,app_id)
        if app['current_stage'] != 'Rejected':
            raise ValueError('Only rejected applications can be restored.')
        cur.execute("SELECT old_stage FROM stage_audit_log WHERE app_id=%s AND new_stage='Rejected' ORDER BY log_id DESC LIMIT 1", (app_id,))
        row = cur.fetchone()
        prior = row['old_stage'] if row and row['old_stage'] in STAGES[:-1] else 'Sourced'
        cur.execute("UPDATE applications SET current_stage=%s WHERE app_id=%s",(prior,app_id))
        return prior


def delete_rejected(recruiter_id, app_id):
    with transaction() as conn, dict_cursor(conn) as cur:
        app = require_application(cur,recruiter_id,app_id)
        if app['current_stage'] != 'Rejected':
            raise ValueError('Only rejected applications can be permanently deleted.')
        cid = app['candidate_id']
        cur.execute("SELECT candidate_id FROM candidates WHERE candidate_id=%s FOR UPDATE",(cid,))
        cur.fetchone()
        cur.execute("DELETE FROM applications WHERE app_id=%s",(app_id,))
        cur.execute("DELETE FROM candidates WHERE candidate_id=%s AND NOT EXISTS (SELECT 1 FROM applications WHERE candidate_id=%s)",(cid,cid))
