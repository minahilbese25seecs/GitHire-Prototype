"""Create a fresh demo or run with --expand to extend an existing course demo."""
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
from importlib import import_module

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


MARKER="-- TEAM DATA BEGIN"
ORIGINALS=[(1, 'gh-demo-lina', 'clinic-booking', 1, 90000000001), (2, 'gh-demo-faris', 'parcel-tracker', 2, 90000000002), (3, 'gh-demo-noor', 'library-loans', 3, 90000000003), (4, 'gh-demo-taha', 'invoice-desk', 4, 90000000004), (5, 'gh-demo-maya', 'campus-map', 5, 90000000005), (6, 'gh-demo-zain', 'event-tickets', 6, 90000000006), (7, 'gh-demo-iqra', 'stock-ledger', 7, 90000000007), (8, 'gh-demo-saad', 'weather-feed', 8, 90000000008), (9, 'gh-demo-hira', 'course-portal', 9, 90000000009), (10, 'gh-demo-ali', 'bus-schedule', 10, 90000000010)]
SKILLS={'Python': 1, 'JavaScript': 2, 'TypeScript': 3, 'Java': 4, 'PHP': 5, 'Go': 6, 'C#': 7, 'HTML': 8, 'CSS': 9, 'SQL': 10, 'React': 11, 'Next.js': 12, 'Vue': 13, 'Angular': 14, 'Tailwind CSS': 15, 'FastAPI': 16, 'Django': 17, 'Flask': 18, 'Express': 19, 'Spring Boot': 20, 'MySQL': 21, 'SQLAlchemy': 22, 'Prisma': 23, 'Mongoose': 24, 'SQL schema': 25, 'Automated tests': 26, 'Pytest': 27, 'Jest': 28, 'Docker': 29, 'Docker Compose': 30, 'GitHub Actions': 31}

def choose_password():
    value=getpass('Choose a password for disabled demo logins only (10+ characters): ')
    if not 10<=len(value)<=1024 or not value.strip() or value!=getpass('Confirm demo password: '):
        raise ValueError('Passwords must match and contain 10 to 1024 characters.')
    return value

def validate_name(name):
    if not re.fullmatch(r'githire_[a-z0-9_]{1,40}_test',name):
        raise ValueError('Only a githire_NAME_test sample database is allowed.')

def expand(cur,password=None):
    cur.execute('SELECT DATABASE()')
    validate_name(cur.fetchone()[0])
    cur.execute('SELECT recruiter_id,email,password_hash FROM recruiters WHERE recruiter_id BETWEEN 1 AND 10 ORDER BY recruiter_id FOR UPDATE')
    accounts=cur.fetchall()
    if [(i,email) for i,email,_ in accounts]!=[(i,f'owner{i}@example.test') for i in range(1,11)]:
        raise ValueError('Expected the ten original demo accounts. No changes made.')
    cur.execute('SELECT recruiter_id,title FROM job_requisitions')
    existing=set(cur.fetchall())
    scripts=[p.read_text(encoding='utf-8').split(MARKER)[1] for p in sorted(HERE.parent.glob('member_[123]_*/demo.sql'))]
    expected=[(int(i),title) for i,title in re.findall(r"^-- Recruiter (\d+) / (.+)$",scripts[0],re.M)]
    check(len(set(expected))==30,'Incomplete member 1 data.')
    if set(expected) & existing:
        if set(expected)<=existing:
            return False
        raise ValueError('Partial demo or a matching title found. Existing data was left intact.')
    cur.execute("""SELECT c.candidate_id,c.github_username,r.repo_name,r.repo_id,r.github_repo_id
        FROM candidates c JOIN repositories r ON c.candidate_id=r.candidate_id
        WHERE r.repo_id BETWEEN 1 AND 10 ORDER BY r.repo_id""")
    check(cur.fetchall()==ORIGINALS,'Original demo profiles required.')
    cur.execute('SELECT skill_name,skill_id FROM skills_catalog')
    skills=dict(cur.fetchall())
    check(all(skills.get(n)==i for n,i in SKILLS.items()),'Unexpected demo skill IDs.')
    for script in scripts:
        for statement in statements(script):
            cur.execute(statement)
    people={}
    for cid,_,_,repo,_ in ORIGINALS:
        cur.execute("""SELECT DISTINCT s.skill_id,s.skill_name,r.last_pushed_at FROM repositories r
          JOIN evidence_files f ON f.repo_id=r.repo_id JOIN detected_evidence e ON e.file_id=f.file_id
          JOIN skills_catalog s ON s.skill_id=e.skill_id WHERE r.repo_id=%s""",(repo,))
        evidence=[dict(skill_id=i,skill_name=n,last_pushed_at=d) for i,n,d in cur.fetchall()]
        people[cid]=dict(evidence=evidence,last_pushed_at=evidence[0]['last_pushed_at'])
    try:
        score=import_module('application.services.metrics_engine').score
    except ModuleNotFoundError as error:
        if error.name!='application': raise
        score=None
    disabled=[i for i,_,h in accounts if h=='!disabled']
    if disabled:
        password=password or choose_password()
        for i in disabled:
            cur.execute("UPDATE recruiters SET password_hash=%s WHERE recruiter_id=%s AND password_hash='!disabled'",(_hash_password(password),i))
    for owner,_,_ in accounts:
        active=set()
        for who,title in expected:
            if who!=owner: continue
            cur.execute('SELECT req_id FROM job_requisitions WHERE recruiter_id=%s AND title=%s',(owner,title))
            rid,=cur.fetchall()
            rid=rid[0]
            if score:
                cur.execute('SELECT skill_id,priority FROM requisition_skills WHERE req_id=%s',(rid,))
                req=[dict(skill_id=i,priority=p) for i,p in cur.fetchall()]
                cur.execute('SELECT app_id,candidate_id FROM applications WHERE req_id=%s',(rid,))
                for app,cid in cur.fetchall():
                    total=score([people[cid]],req)['total']
                    cur.execute('UPDATE applications SET readiness_score=%s WHERE app_id=%s',(total,app))
            cur.execute("""SELECT a.candidate_id,a.current_stage,
                (SELECT COUNT(*) FROM recruiter_notes n WHERE n.app_id=a.app_id AND n.recruiter_id=%s),
                (SELECT COUNT(*) FROM interview_questions q WHERE q.app_id=a.app_id),
                (SELECT COUNT(*) FROM ai_drafts d WHERE d.app_id=a.app_id AND d.candidate_summary IS NOT NULL),
                (SELECT COUNT(*) FROM ai_drafts d WHERE d.app_id=a.app_id AND d.email_body IS NOT NULL),
                (SELECT COUNT(*) FROM stage_audit_log l WHERE l.app_id=a.app_id)
                FROM applications a WHERE a.req_id=%s""",(owner,rid))
            rows=cur.fetchall()
            if len(rows)!=5 or sum(r[1]=='Interview' for r in rows)!=2 or sum(r[1]=='Rejected' for r in rows)!=1:
                raise ValueError('Unexpected pipeline distribution.')
            for cid,stage,notes,questions,summaries,emails,audits in rows:
                if notes!=1 or audits!=int(stage!='Sourced') or (questions,summaries,emails)!=((5,1,1) if stage=='Interview' else (0,0,0)):
                    raise ValueError('Missing or duplicate demo records.')
                if stage!='Rejected':active.add(cid)
        if active!=set(people):raise ValueError('Incomplete active developer coverage.')
    return True

def update_existing():
    s=get_settings()
    validate_name(s.db_name)
    if s.db_name!='githire_course_test' and sys.argv[2:]!=[s.db_name]:
        raise ValueError('For a custom demo, pass the configured test database name as the only argument.')
    print('Demo target',s.db_host,s.db_port,s.db_name)
    with mysql.connector.connect(**s.mysql_options()) as conn:
        try:
            with conn.cursor() as cur:
                inspect_schema(cur,strict=False)
                changed=expand(cur)
            if changed:
                conn.commit()
                print('Committed. Each of the ten demo accounts gained 3 roles, 10 distinct active developers and 6 interview packs.')
            else:
                conn.rollback()
                print('All 30 role titles already present. No changes made.')
        except BaseException:
            conn.rollback()
            raise


def main():
    if sys.argv[1:2]==["--expand"]:
        return update_existing()
    s=get_settings()
    name=sys.argv[1] if len(sys.argv)>1 else 'githire_course_test'
    check(bool(re.fullmatch('githire_[a-z0-9_]{1,40}_test',name)) and name!=s.db_name.lower(),
          'Use a new githire_NAME_test distinct from DB_NAME')
    password=choose_password()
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
        with conn.cursor() as cur:
            cur.execute("SELECT DATABASE()")
            check(cur.fetchone()[0]==name,'Unexpected database')
            for path in sorted(HERE.parent.glob('member_[123]_*/demo.sql')):
                for sql in statements(path.read_text(encoding="utf-8").split(MARKER)[0]):
                    cur.execute(sql)

            cur.execute("SELECT COUNT(*) FROM stage_audit_log")
            check(cur.fetchone()[0]==20,'Stage seed mismatch')
            check(expand(cur,password),'Expected a fresh demo')
        conn.commit()
        verify(conn)
        result=collect(conn)
        result['passed']=['seed commit','closed job','owner isolation','duplicate application',
                          'foreign key','stage audit and rollback','failed snapshot rollback','pipeline totals']
        out=HERE / Path(name+'_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
        out.write_text(json.dumps(result,default=str,indent=2),encoding='utf-8')
        print(result['rows'])
        for plan in result['plans']:
            print(plan['rows'])
        print('Passed. MySQL evidence:',out)
    finally:
        conn.rollback()
        conn.close()

if __name__=='__main__':
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
    except mysql.connector.Error as exc:
        if exc.errno==1007:
            sys.exit('Database already exists. Choose another name, e.g. githire_second_test.')
        sys.exit(f'MySQL {exc.errno}: {exc.msg}')
