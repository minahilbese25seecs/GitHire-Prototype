"""Validate required object names. MySQL can hide triggers from limited accounts."""
import sys
from .connection import connection

TABLES = """recruiters skills_catalog job_requisitions requisition_skills candidates
repositories repo_languages evidence_files detected_evidence applications recruiter_notes
stage_audit_log ai_drafts interview_questions""".split()
EXPECTED = {
    "tables": ("table", TABLES),
    "views": ("table", ["vw_candidate_language_summary","vw_requisition_evidence_matrix"]),
    "routines": ("routine", ["sp_refresh_candidate_snapshot","sp_role_pipeline"]),
    "triggers": ("trigger", ["trg_open_role_only","trg_after_application_stage_update"]),
}

def inspect_schema(cur, strict=True):
    for source,(prefix,names) in EXPECTED.items():
        sql=f"SELECT {prefix}_name FROM information_schema.{source} WHERE {prefix}_schema=DATABASE()"
        if source=="tables":
            sql+=" AND table_type='BASE TABLE'"
        cur.execute(sql)
        missing=set(names)-{row[0] for row in cur.fetchall()}
        if missing:
            if source=="triggers" and not strict:
                print("Unverified triggers (missing or hidden by permissions):",sorted(missing))
                continue
            raise ValueError(f"Missing or hidden {source}: {sorted(missing)}")
        print(source,len(names),"verified")
    cur.execute("SELECT question_no,repository,question,expected_answer FROM interview_questions LIMIT 0")
    cur.fetchall()
    cur.execute("SELECT COUNT(*) FROM skills_catalog")
    if cur.fetchone()[0]<31:
        raise ValueError("Incomplete skills catalog")

if __name__=="__main__":
    try:
        with connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT DATABASE(),VERSION()")
            print(*cur.fetchone())
            inspect_schema(cur,strict=False)
    except ValueError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(f"MySQL check failed (code {getattr(exc,'errno',None)}). Check connection, account and schema version.")