"""Fictional in-session fixtures. Never inserted into the real MySQL database."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from application.services.recruitment_service import Workspace, analyze_snapshot, STAGES
from application.services.ai_assistant import generate
from application.services.validation import _draft_fields

SKILLS=[('Python','Language'),('JavaScript','Language'),('TypeScript','Language'),('Java','Language'),('PHP','Language'),('Go','Language'),('C#','Language'),('HTML','Language'),('CSS','Language'),('SQL','Language'),('React','Frontend'),('Next.js','Frontend'),('Vue','Frontend'),('Angular','Frontend'),('Tailwind CSS','Frontend'),('FastAPI','Backend'),('Django','Backend'),('Flask','Backend'),('Express','Backend'),('Spring Boot','Backend'),('MySQL','Database'),('SQLAlchemy','Database'),('Prisma','Database'),('Mongoose','Database'),('SQL schema','Database'),('Automated tests','Testing'),('Pytest','Testing'),('Jest','Testing'),('Docker','DevOps'),('Docker Compose','DevOps'),('GitHub Actions','DevOps')]

def _now():return datetime.now(timezone.utc).replace(tzinfo=None)

class FixtureWorkspace(Workspace):
    demo=True
    def __init__(self):
        super().__init__({'recruiter_id':1,'full_name':'Alex · Demo Recruiter','email':'demo@example.invalid'})
        self._skills=[{'skill_id':i+1,'skill_name':n,'category':c} for i,(n,c) in enumerate(SKILLS)]
        self._jobs={};self._candidates={};self._apps={};self._notes={};self._audits={};self._drafts={}
        profiles=[
          ('maya-demo','Maya Chen','Lahore, PK','Building thoughtful interfaces and accessible design systems.',['React','TypeScript','Tailwind CSS','Next.js','Automated tests','Jest','GitHub Actions'],['TypeScript','CSS','JavaScript'],['canvas-ui','atlas-dashboard','accessibility-kit'],[7,40,100], [128,84,39]),
          ('omar-demo','Omar Hassan','Islamabad, PK','APIs, data pipelines and reliable backend systems.',['Python','FastAPI','MySQL','SQLAlchemy','Automated tests','Pytest','Docker','GitHub Actions'],['Python','SQL','Dockerfile'],['relay-api','ledger-service','queue-lab'],[3,62,130], [96,62,18]),
          ('sara-demo','Sara Ali','Karachi, PK','Full-stack product development, from schema to screen.',['React','TypeScript','Python','FastAPI','Prisma','MySQL','Docker','Automated tests'],['TypeScript','Python','CSS'],['orbit-platform','marketplace-api','studio-web'],[12,71,155], [156,73,44]),
          ('leo-demo','Leo Martin','Remote','Simple services, practical tooling and open-source learning.',['Python','Flask','SQL schema','Docker'],['Python','HTML','SQL'],['notebook-api','inventory-core','tiny-tools'],[33,210,300], [35,21,8]),
        ]
        for cid,(user,name,location,bio,skills,langs,names,days,stars) in enumerate(profiles,1):
            repos=[]
            for index,repo_name in enumerate(names):
                repo_id=cid*100+index
                evidence=[{'evidence_id':repo_id*100+q,'repo_id':repo_id,'skill_id':next(s['skill_id'] for s in self._skills if s['skill_name']==skill),
                           'skill_name':skill,'category':next(s['category'] for s in self._skills if s['skill_name']==skill),
                           'artifact_type':'Test' if skill in {'Automated tests','Pytest','Jest'} else 'Config' if skill in {'Docker','GitHub Actions'} else 'Manifest',
                           'file_path':'package.json' if skill in {'React','Next.js','TypeScript','Prisma','Tailwind CSS','Jest'} else 'requirements.txt',
                           'github_file_url':''} for q,skill in enumerate(skills if index<2 else skills[:3])]
                repos.append({'repo_id':repo_id,'candidate_id':cid,'github_repo_id':8_000_000+repo_id,'repo_name':repo_name,
                              'html_url':'','default_branch':'main','stars_count':stars[index],'forks_count':index+2,
                              'last_pushed_at':_now()-timedelta(days=days[index]),'created_at':_now()-timedelta(days=400+index*50),
                              'languages':[{'language_name':lang,'byte_count':max(100,30000//(i+1)-index*400)} for i,lang in enumerate(langs)],'evidence':evidence})
            self._candidates[cid]={'profile':{'candidate_id':cid,'github_username':user,'display_name':name,'bio':bio,'location':location,'public_repos':len(repos)+10,'followers':80+cid*32,'last_synced_at':_now()},'repositories':repos}
        def requirements(names):return [{'skill_id':next(s['skill_id'] for s in self._skills if s['skill_name']==n),'priority':p} for n,p in names]
        self.create_job('Senior Frontend Engineer','Frontend',requirements([('React','Mandatory'),('TypeScript','Mandatory'),('Tailwind CSS','Preferred'),('Automated tests','Preferred')]))
        self.create_job('Python Backend Developer','Backend',requirements([('Python','Mandatory'),('FastAPI','Mandatory'),('MySQL','Mandatory'),('Docker','Preferred')]))
        self.create_job('Full-Stack Product Engineer','Full-Stack',requirements([('React','Mandatory'),('FastAPI','Mandatory'),('MySQL','Preferred'),('Automated tests','Preferred')]))
        for cid,rid,stage in [(1,1,'Shortlisted'),(2,2,'Technical Review'),(3,3,'Interview'),(4,2,'Sourced'),(3,1,'Sourced')]:
            aid=self.source(cid,rid)
            if stage!='Sourced':self.stage(aid,stage)
        self.add_note(1,'Review the component architecture and accessibility choices during the technical discussion.')
    def skills(self):return deepcopy(self._skills)
    def jobs(self,status=None):
        return [dict(deepcopy(j),candidate_count=sum(a['req_id']==j['req_id'] for a in self._apps.values())) for j in self._jobs.values() if status is None or j['status']==status]
    def job(self,rid):
        if rid not in self._jobs:raise ValueError('Job not found.')
        return deepcopy(self._jobs[rid])
    def _job_fields(self,title,track,skills):
        from application.services.validation import _validate
        title,rows=_validate(title,track,'Open',skills)
        lookup={s['skill_id']:s for s in self._skills}
        if any(sid not in lookup for sid,_ in rows):raise ValueError('Unknown skill.')
        return title,[dict(lookup[sid],priority=priority) for sid,priority in rows]
    def create_job(self,title,track,skills):
        title,skills=self._job_fields(title,track,skills);rid=max(self._jobs,default=0)+1
        self._jobs[rid]={'req_id':rid,'recruiter_id':self.owner,'title':title,'role_track':track,'status':'Open','created_at':_now(),'skills':skills}
        return rid
    def edit_job(self,rid,title,track,status,skills):
        self.job(rid);title,skills=self._job_fields(title,track,skills)
        if status not in {'Open','Closed'}:raise ValueError('Invalid status.')
        self._jobs[rid].update(title=title,role_track=track,status=status,skills=skills)
        for app in self._apps.values():
            if app['req_id']==rid:app['readiness_score']=None
    def delete_job(self,rid):
        self.job(rid)
        if any(a['req_id']==rid for a in self._apps.values()):raise ValueError('This job has applications. Close it to preserve history.')
        del self._jobs[rid]
    def candidates(self):return [deepcopy(c['profile']) for c in self._candidates.values()]
    def search(self,query):
        return [{'username':c['profile']['github_username'],'url':'','avatar':''} for c in self._candidates.values() if query.casefold() in (c['profile']['github_username']+' '+c['profile']['display_name']).casefold()]
    def scan(self,username,progress=None):
        for cid,c in self._candidates.items():
            if c['profile']['github_username']==username.strip():return cid
        raise ValueError('Demo mode contains four fictional candidates. Switch to Live MySQL mode to scan a real GitHub account.')
    def analysis(self,cid,req_id=None):
        if cid not in self._candidates:raise ValueError('Candidate not found.')
        return analyze_snapshot(deepcopy(self._candidates[cid]),self.job(req_id) if req_id else None)
    def applications(self,req_id=None,stage=None):
        result=[]
        for a in self._apps.values():
            if (req_id is None or a['req_id']==req_id) and (stage is None or a['current_stage']==stage):
                c=self._candidates[a['candidate_id']]['profile'];j=self.job(a['req_id'])
                result.append(dict(deepcopy(a),github_username=c['github_username'],display_name=c['display_name'],last_synced_at=c['last_synced_at'],title=j['title'],role_track=j['role_track']))
        return result
    def application(self,aid):
        for row in self.applications():
            if row['app_id']==aid:return row
        raise ValueError('Application not found.')
    def source(self,cid,rid):
        if self.job(rid)['status']!='Open':raise ValueError('Reopen this job before adding candidates.')
        for a in self._apps.values():
            if a['candidate_id']==cid and a['req_id']==rid:return a['app_id']
        value=self.analysis(cid,rid)['indicator']['total'];aid=max(self._apps,default=0)+1
        self._apps[aid]={'app_id':aid,'candidate_id':cid,'req_id':rid,'current_stage':'Sourced','readiness_score':value,'updated_at':_now()}
        return aid
    def stage(self,aid,stage):
        self.application(aid)
        if stage not in STAGES:raise ValueError('Invalid pipeline stage.')
        app=self._apps[aid];old=app['current_stage']
        if old!=stage:
            self._audits.setdefault(aid,[]).append({'log_id':len(self._audits.get(aid,[]))+1,'old_stage':old,'new_stage':stage,'changed_at':_now()})
            app.update(current_stage=stage,updated_at=_now())
    def notes(self,aid):self.application(aid);return deepcopy(self._notes.get(aid,[]))
    def add_note(self,aid,text):
        self.application(aid)
        if not text.strip():raise ValueError('Write a note first.')
        self._notes.setdefault(aid,[]).append({'note_id':len(self._notes.get(aid,[]))+1,'note_text':text.strip(),'created_at':_now(),'full_name':self.recruiter['full_name']})
    def audit(self,aid):self.application(aid);return deepcopy(self._audits.get(aid,[]))
    def drafts(self,aid):self.application(aid);return deepcopy(self._drafts.get(aid,[]))
    def save_draft(self,aid,summary,subject,body):
        self.application(aid)
        result=dict(candidate_summary=summary,email_subject=subject,email_body=body)
        self._drafts.setdefault(aid,[]).insert(0,dict(result,draft_id=sum(len(d) for d in self._drafts.values())+1,app_id=aid,generated_at=_now()))
        return result
    def edit_draft(self,aid,did,summary,subject,body):
        self.application(aid);_draft_fields(summary,subject,body)
        for draft in self._drafts.get(aid,[]):
            if draft['draft_id']==did:
                draft.update(candidate_summary=summary,email_subject=subject,email_body=body);return
        raise ValueError('Draft not found.')
    def refresh_scores(self,rid):
        for app in self._apps.values():
            if app['req_id']==rid:app['readiness_score']=self.analysis(app['candidate_id'],rid)['indicator']['total']
    def matrix(self,rid):
        result=[]
        for a in self.applications(rid):
            indicator=self.analysis(a['candidate_id'],rid)['indicator']
            row={'app_id':a['app_id'],'github_username':a['github_username']}
            for key,priority in [('mandatory','Mandatory'),('preferred','Preferred')]:
                row[key+'_total']=sum(s['priority']==priority for s in self.job(rid)['skills'])
                row[key+'_matched']=sum(s['priority']==priority for s in indicator['matched'])
            result.append(row)
        return result
    def health(self):return {'database':'Session-only fictional demo','mode':'Demo'}
