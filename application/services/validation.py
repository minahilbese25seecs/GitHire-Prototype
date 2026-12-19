"""Validation shared by local workspace operations and test fixtures."""

ROLE_TRACKS = ('Frontend', 'Backend', 'Full-Stack')
PRIORITIES = ('Mandatory', 'Preferred')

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
