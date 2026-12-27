"""One explicitly saved interview pack per application, with optimistic locking."""
import json
from database.member_4_integration.connection import transaction, dict_cursor, require_application

def _canonical(rows):
    return tuple(tuple(' '.join(r[k].split()) for k in ('repository','question','expected_answer')) for r in (rows or []))

def _read(cur, aid):
    try:
        cur.execute("SELECT * FROM interview_questions WHERE app_id=%s FOR UPDATE",(aid,))
    except Exception as exc:
        if getattr(exc,'errno',None)==1146:
            raise ValueError('Run the database interview upgrade once before using Interview Studio. See database/README.md.') from None
        raise
    rows=cur.fetchall()
    if not rows:
        return None
    if 'content' in rows[0]:
        return json.loads(rows[0]['content'])
    return [{k:r[k] for k in ('repository','question','expected_answer')}
            for r in sorted(rows,key=lambda x:x['question_no'])]

def get(owner,aid):
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,owner,aid)
        return _read(cur,aid)

def save(owner,aid,rows,expected):
    with transaction() as conn, dict_cursor(conn) as cur:
        app=require_application(cur,owner,aid)
        if app['current_stage'] != 'Interview':
            raise ValueError('Move the application to Interview before saving questions.')
        current=_read(cur,aid)
        if _canonical(current)!=_canonical(expected):
            raise ValueError('Saved questions changed. Reopen the editor before saving.')
        if _canonical(current)==_canonical(rows):
            raise ValueError('These questions are already saved.')
        if not 5 <= len(rows) <= 8 or len({' '.join(r['question'].split()).casefold() for r in rows}) != len(rows):
            raise ValueError('Save 5 to 8 distinct questions.')
        if 'content' not in cur.column_names:
            cur.execute("DELETE FROM interview_questions WHERE app_id=%s",(aid,))
            cur.executemany('''INSERT INTO interview_questions
                (app_id,question_no,repository,question,expected_answer)
                VALUES (%s,%s,%s,%s,%s)''',
                [(aid,i,r['repository'],r['question'],r['expected_answer']) for i,r in enumerate(rows,1)])
            return
        content=json.dumps(rows,ensure_ascii=False)
        cur.execute("INSERT INTO interview_questions (app_id,content) VALUES (%s,%s) ON DUPLICATE KEY UPDATE content=%s",(aid,content,content))

def delete(owner,aid,expected):
    with transaction() as conn, dict_cursor(conn) as cur:
        require_application(cur,owner,aid)
        if _canonical(_read(cur,aid))!=_canonical(expected):
            raise ValueError('Saved questions changed. Reopen the editor before deleting.')
        cur.execute("DELETE FROM interview_questions WHERE app_id=%s",(aid,))
