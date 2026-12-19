from application.services.evidence_analyzer import analyze,manifest_skills,classify
CATALOG=[{'skill_id':i,'skill_name':name} for i,name in enumerate(['React','FastAPI','Vue','Automated tests','Docker','GitHub Actions','SQL schema','Python','TypeScript','Express','Spring Boot','MySQL','Tailwind CSS','SQLAlchemy'],1)]

def test_json_dependencies_exact_names():
    assert manifest_skills('package.json','{"dependencies":{"react":"^18","not-express":"1"},"devDependencies":{"tailwindcss":"4"}}')=={'React','Tailwind CSS'}

def test_python_requirements_and_toml():
    assert manifest_skills('requirements.txt','fastapi>=1\n# django\nSQLAlchemy[asyncio]>=2\n')=={'FastAPI','SQLAlchemy'}
    text='[project]\ndependencies=["fastapi>=1"]\n[tool.poetry.dependencies]\nmysql-connector-python="*"\n'
    assert manifest_skills('pyproject.toml',text)=={'FastAPI','MySQL'}

def test_xml_namespaces_and_malformed_manifests():
    assert manifest_skills('pom.xml','<project xmlns="x"><dependencies><dependency><artifactId>spring-boot-starter-web</artifactId></dependency></dependencies></project>')=={'Spring Boot'}
    assert manifest_skills('package.json','broken')==set()
    assert manifest_skills('pyproject.toml','not = [valid')==set()

def test_ignore_build_vendor_and_link_encoding():
    repo={'repo_name':'my-app','default_branch':'feature/ui','files':['node_modules/react/index.tsx','dist/a.py','vendor/test_x.py','src/components/My Card.tsx','.github/workflows/check.yml','Dockerfile','tests/test_api.py','db/schema.sql'],'manifests':{'node_modules/x/package.json':'{"dependencies":{"react":"1"}}'}}
    rows=analyze('my-user',repo,CATALOG)
    assert not any(r['file_path'].startswith(('node_modules','dist','vendor')) for r in rows)
    assert any('feature%2Fui/src/components/My%20Card.tsx' in r['github_file_url'] for r in rows)
    names={r['skill_name'] for r in rows}
    assert {'GitHub Actions','Docker','Automated tests','SQL schema','TypeScript'}<=names
    assert 'React' not in names

def test_roles_and_duplicate_artifacts():
    assert classify([{'evidence':[{'skill_name':'React'},{'skill_name':'FastAPI'}]}])=='Full-Stack'
    assert classify([{'evidence':[{'skill_name':'React'}]}])=='Frontend'
    assert classify([])=='Unclassified'
    rows=analyze('user',{'repo_name':'x','files':['Dockerfile','Dockerfile'],'manifests':{}},CATALOG)
    assert len(rows)==1
