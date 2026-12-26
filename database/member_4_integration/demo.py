"""Create a separate course database. Never reset or reuse an existing schema."""
from datetime import datetime
from getpass import getpass
from pathlib import Path
import json
import re
import sys
import mysql.connector
from .settings import get_settings
from .init_db import initialize, statements
from .doctor import TABLES, inspect_schema
from ..member_1_accounts_jobs.recruiter_repo import _hash_password

HERE=Path(__file__).resolve().parent

def check(ok, message):
    if not ok:
        raise ValueError(message)

def blocked(cur,sql,code):
    try:
        cur.execute(sql)
    except mysql.connector.Error as exc:
        if exc.errno==code:
            return
        raise
    raise ValueError("Integrity check unexpectedly allowed a write")

def collect(conn):
    results={}
    with conn.cursor() as cur:
        inspect_schema(cur)
        counts={}
        for table in TABLES:
            cur.execute("SELECT COUNT(*) FROM "+table)
            counts[table]=cur.fetchone()[0]
            check(counts[table]>=10,table+" needs more data")
        results["rows"]=counts
        cur.execute("SELECT VERSION(),DATABASE(),CURRENT_TIMESTAMP")
        results["server_database_time"]=cur.fetchone()
        for name in ("reports","plans"):
            results[name]=[]
            for sql in statements((HERE/(name+'.sql')).read_text(encoding='utf-8')):
                cur.execute(sql)
                rows=[dict(zip(cur.column_names,row)) for row in cur.fetchall()]
                results[name].append(dict(sql=sql,rows=rows))
        check(len(results['reports'])>=10,'Missing reports')
        cur.execute('CALL sp_role_pipeline(1,1)')
        pipeline=cur.fetchall()
        while cur.nextset():
            if cur.with_rows:
                cur.fetchall()
        check(sum(r[1] for r in pipeline)==2,'Pipeline count mismatch')
        results['pipeline']=pipeline
    conn.rollback()
    return results

def verify(conn):
    # All writes here are confined to the new sample schema.
    with conn.cursor() as cur:
        cur.execute("UPDATE job_requisitions SET status='Closed' WHERE req_id=1")
        blocked(cur,"INSERT INTO applications(candidate_id,req_id) VALUES(4,1)",1644)
        blocked(cur,"CALL sp_role_pipeline(2,1)",1644)
        blocked(cur,"INSERT INTO applications(candidate_id,req_id) VALUES(2,2)",1062)
        blocked(cur,"INSERT INTO recruiter_notes(app_id,recruiter_id,note_text) VALUES(9999,1,'bad')",1452)
        cur.execute("UPDATE applications SET current_stage='Rejected' WHERE app_id=1")
        cur.execute("SELECT COUNT(*) FROM stage_audit_log WHERE app_id=1")
        check(cur.fetchone()[0]==2,'Stage trigger did not log change')
        conn.rollback()
        cur.execute("SELECT current_stage,status,(SELECT COUNT(*) FROM stage_audit_log WHERE app_id=1) FROM applications JOIN job_requisitions USING(req_id) WHERE app_id=1")
        check(cur.fetchone()==('Interview','Open',1),'Rollback failed')
        conn.rollback()
        # The refresh procedure controls its own transaction. An invalid FK
        # after deleting old rows must restore the original snapshot.
        bad=[dict(github_repo_id=75000,repo_name='rollback',html_url='https://example.test',
                  default_branch='main',stars_count=0,forks_count=0,
                  evidence=[dict(skill_id=9999,artifact_type='Test',file_path='a',github_file_url='b')])]
        try:
            cur.callproc('sp_refresh_candidate_snapshot',('gh-demo-lina','Bad','','',1,0,json.dumps(bad),0))
        except mysql.connector.Error as exc:
            if exc.errno!=1452:
                raise
        else:
            raise ValueError('Snapshot accepted invalid evidence')
        cur.execute("SELECT display_name,repo_name FROM candidates JOIN repositories USING(candidate_id) WHERE candidate_id=1")
        check(cur.fetchall()==[('Lina','clinic-booking')],'Snapshot rollback failed')
        conn.rollback()

def main():
    s=get_settings()
    name=sys.argv[1] if len(sys.argv)>1 else 'githire_course_test'
    check(bool(re.fullmatch('githire_[a-z0-9_]{1,40}_test',name)) and name!=s.db_name.lower(),
          'Use a new githire_NAME_test distinct from DB_NAME')
    print('Creating',name,'on',s.db_host,s.db_port)
    conn=mysql.connector.connect(host=s.db_host,port=s.db_port,user='root',
        password=getpass('MySQL root password: '),autocommit=False,charset='utf8mb4')
    try:
        with conn.cursor() as cur:
            # CREATE without IF NOT EXISTS refuses any pre-existing database.
            cur.execute(f'CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            cur.execute("SET SESSION auto_increment_increment=1")
            cur.execute("SET SESSION auto_increment_offset=1")
        initialize(conn,name)
        password=getpass('Choose a new demo login password for owner1@example.test (10+ characters): ')
        check(len(password)>=10,'Demo password too short')
        with conn.cursor() as cur:
            cur.execute("SELECT DATABASE()")
            check(cur.fetchone()[0]==name,'Unexpected database')
            for path in sorted(HERE.parent.glob('member_[123]_*/demo.sql')):
                for sql in statements(path.read_text(encoding='utf-8')):
                    cur.execute(sql)
            cur.execute("UPDATE recruiters SET password_hash=%s WHERE recruiter_id=1",(_hash_password(password),))
            cur.execute("SELECT COUNT(*) FROM stage_audit_log")
            check(cur.fetchone()[0]==20,'Stage seed mismatch')
        conn.commit()
        verify(conn)
        result=collect(conn)
        result['passed']=['seed commit','closed job','owner isolation','duplicate application',
                          'foreign key','stage audit and rollback','failed snapshot rollback','pipeline totals']
        out=Path(name+'_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
        out.write_text(json.dumps(result,default=str,indent=2),encoding='utf-8')
        print(result['rows'])
        for plan in result['plans']:
            print([(r['type'],r['key'],r['rows'],r['Extra']) for r in plan['rows']])
        print('Passed. MySQL evidence:',out)
    finally:
        conn.rollback()
        conn.close()

if __name__=='__main__':
    try:
        main()
    except mysql.connector.Error as exc:
        if exc.errno==1007:
            sys.exit('Database already exists. Choose another name, e.g. githire_second_test.')
        sys.exit(f'MySQL {exc.errno}: {exc.msg}')