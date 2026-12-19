"""Deterministic evidence; no claim that detected dependencies prove proficiency."""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import PurePosixPath
from urllib.parse import quote
try:
    import tomllib
except ImportError:
    import tomli as tomllib
from application.services.github_client import included

JS_SKILLS={'react':'React','next':'Next.js','vue':'Vue','@angular/core':'Angular','tailwindcss':'Tailwind CSS','express':'Express','prisma':'Prisma','@prisma/client':'Prisma','mongoose':'Mongoose','jest':'Jest'}
PY_SKILLS={'fastapi':'FastAPI','django':'Django','flask':'Flask','mysql-connector':'MySQL','mysql-connector-python':'MySQL','sqlalchemy':'SQLAlchemy','pytest':'Pytest'}
EXTENSIONS={'.py':'Python','.js':'JavaScript','.jsx':'JavaScript','.ts':'TypeScript','.tsx':'TypeScript','.java':'Java','.php':'PHP','.go':'Go','.cs':'C#','.html':'HTML','.css':'CSS','.sql':'SQL'}

def _dep_name(text):
    return re.split(r'[\s\[<>=!~;(@]',text.strip().lower(),maxsplit=1)[0].replace('_','-')

def manifest_skills(path,text):
    name=PurePosixPath(path).name;found=set()
    try:
        if name=='package.json':
            data=json.loads(text)
            names=set()
            for group in ('dependencies','devDependencies','peerDependencies','optionalDependencies'):
                names.update(data.get(group,{}) or {})
            found.update(v for k,v in JS_SKILLS.items() if k in names)
        elif name=='requirements.txt':
            names={_dep_name(line) for line in text.splitlines() if line.strip() and not line.lstrip().startswith(('#','-'))}
            found.update(v for k,v in PY_SKILLS.items() if k in names)
        elif name=='pyproject.toml':
            data=tomllib.loads(text);deps=list(data.get('project',{}).get('dependencies',[]))
            for group in data.get('project',{}).get('optional-dependencies',{}).values():deps.extend(group)
            poetry=data.get('tool',{}).get('poetry',{})
            deps.extend(poetry.get('dependencies',{}).keys())
            for group in poetry.get('group',{}).values():deps.extend(group.get('dependencies',{}).keys())
            names={_dep_name(x) for x in deps}
            found.update(v for k,v in PY_SKILLS.items() if k in names)
        elif name=='pom.xml':
            root=ET.fromstring(text)
            artifacts=[n.text or '' for n in root.iter() if n.tag.split('}')[-1]=='artifactId']
            if any(x.startswith('spring-boot') for x in artifacts):found.add('Spring Boot')
        elif name=='composer.json':
            data=json.loads(text);names=set(data.get('require',{}))|set(data.get('require-dev',{}))
            if 'ext-pdo_mysql' in names or 'ext-mysqli' in names:found.add('MySQL')
    except (ValueError,TypeError,AttributeError,ET.ParseError):
        # Bad syntax cannot be evidence of a framework; file/path evidence is
        # still evaluated independently. Never execute repository code.
        return set()
    return found

def analyze(owner,repo,skills):
    catalog={s['skill_name']:s['skill_id'] for s in skills};evidence=[];seen=set()
    branch=repo.get('default_branch') or 'main';name=repo['repo_name']
    def add(skill,kind,path):
        if skill not in catalog or (skill,kind,path) in seen:return
        seen.add((skill,kind,path))
        url=f'https://github.com/{quote(owner,safe="")}/{quote(name,safe="")}/blob/{quote(branch,safe="")}/{quote(path,safe="/")}'
        evidence.append({'skill_id':catalog[skill],'skill_name':skill,'artifact_type':kind,'file_path':path,'github_file_url':url})
    for path,text in repo.get('manifests',{}).items():
        if included(path):
            for skill in sorted(manifest_skills(path,text)):add(skill,'Manifest',path)
    for path in repo.get('files',[]):
        if not included(path):continue
        p=PurePosixPath(path);parts=set(p.parts);lower=path.lower();ext=p.suffix.lower()
        test=bool(parts&{'tests','__tests__','test'}) or p.name.startswith('test_') or '.spec.' in p.name or '.test.' in p.name
        component=ext in {'.tsx','.jsx','.vue'} or bool(parts&{'components','pages'})
        route=bool(parts&{'routes','controllers','api'}) or p.name=='urls.py'
        kind='Test' if test else 'Component' if component else 'Route' if route else 'Config'
        # Config is the schema's generic artifact bucket for language source files.
        if ext in EXTENSIONS:add(EXTENSIONS[ext],kind,path)
        if ext=='.vue':add('Vue','Component',path)
        if test:add('Automated tests','Test',path)
        if p.name=='Dockerfile' or p.name.startswith('Dockerfile.'):add('Docker','Config',path)
        if p.name in {'docker-compose.yml','docker-compose.yaml','compose.yml','compose.yaml'}:
            add('Docker Compose','Config',path);add('Docker','Config',path)
        if lower.startswith('.github/workflows/') and ext in {'.yml','.yaml'}:add('GitHub Actions','Config',path)
        if ext=='.sql':add('SQL schema','Config',path)
    return evidence

def classify(repositories):
    names={e.get('skill_name') for r in repositories for e in r.get('evidence',[])}
    frontend=bool(names&{'React','Next.js','Vue','Angular','Tailwind CSS','HTML','CSS'})
    backend=bool(names&{'FastAPI','Django','Flask','Express','Spring Boot'})
    return 'Full-Stack' if frontend and backend else 'Frontend' if frontend else 'Backend' if backend else 'Unclassified'
