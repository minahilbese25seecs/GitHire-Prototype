"""Non-destructive MySQL initialization. Credentials are prompted, never logged."""
from pathlib import Path
import argparse
import getpass
import sys
import mysql.connector
from database.member_4_integration.settings import get_settings,PROJECT_ROOT

# mysql-client DELIMITER is not SQL; split scripts while retaining procedure bodies.
def statements(text):
    delimiter=';';buffer=[]
    for line in text.splitlines():
        if line.strip().upper().startswith('DELIMITER '):
            if any(x.strip() and not x.lstrip().startswith('--') for x in buffer):
                raise ValueError('Unexpected SQL before DELIMITER directive')
            buffer=[];delimiter=line.strip().split(maxsplit=1)[1];continue
        buffer.append(line)
        if line.rstrip().endswith(delimiter):
            statement='\n'.join(buffer).rstrip()[:-len(delimiter)].strip()
            if statement:yield statement
            buffer=[]
    if any(x.strip() and not x.lstrip().startswith('--') for x in buffer):raise ValueError('Unterminated SQL statement')

def initialize(conn,database='githire'):
    with conn.cursor() as cur:
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE'",(database,))
        existing=cur.fetchall()
        if existing:raise ValueError('Database already has tables. Initialization stopped to protect existing data. Use doctor.py or a separate empty database.')
        for filename in (
            'member_4_integration/create_database.sql',
            'member_1_accounts_jobs/schema.sql',
            'member_2_candidate_data/schema.sql',
            'member_3_recruitment/schema.sql',
            'member_3_recruitment/interviews.sql',
            'member_1_accounts_jobs/seed_skills.sql',
            'member_2_candidate_data/procedures.sql',
            'member_1_accounts_jobs/procedures.sql',
            'member_3_recruitment/triggers.sql',
            'member_4_integration/views.sql',
        ):
            text=(PROJECT_ROOT/'database'/filename).read_text()
            # DB_NAME is validated as a simple identifier by settings.
            if database!='githire':text=text.replace('DATABASE IF NOT EXISTS githire','DATABASE IF NOT EXISTS `'+database+'`').replace('USE githire;','USE `'+database+'`;')
            for statement in statements(text):cur.execute(statement)
    conn.commit()

def main():
    parser=argparse.ArgumentParser(description='Initialize an empty MySQL database without deleting data.')
    parser.add_argument('--admin-user',default='root')
    parser.add_argument('--upgrade-interviews',action='store_true',help='Add the interview table to an existing GitHire database without replacing data.')
    args=parser.parse_args();s=get_settings()
    password=getpass.getpass(f'MySQL password for {args.admin_user}: ')
    conn=mysql.connector.connect(host=s.db_host,port=s.db_port,user=args.admin_user,password=password,autocommit=False)
    try:
        if args.upgrade_interviews:
            with conn.cursor() as cur:
                cur.execute('USE `'+s.db_name+'`')
                for statement in statements((PROJECT_ROOT/'database/member_3_recruitment/interviews.sql').read_text()):
                    cur.execute(statement)
            conn.commit()
            print('Interview table is ready. Existing data is unchanged.')
            return
        initialize(conn,s.db_name)
        print('Schema, seed catalog, procedures, triggers and views installed.')
        print('Create the application account using README.md, then run python -m database.member_4_integration.doctor.')
    finally:conn.close()

if __name__=='__main__':
    try:main()
    except (mysql.connector.Error,ValueError) as exc:
        print('Initialization failed:',str(exc));sys.exit(1)