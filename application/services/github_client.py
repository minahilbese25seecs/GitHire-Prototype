"""Public GitHub REST API only. Never persist a silently partial scan."""
import base64
from datetime import datetime, timezone
import time
import re
from urllib.parse import quote
import requests
from application.config.settings import get_settings

class GitHubError(RuntimeError):
    pass

class RateLimitError(GitHubError):
    pass

IGNORED = {'node_modules','venv','.venv','dist','build','__pycache__','.git','vendor'}
MANIFESTS = {'package.json','requirements.txt','pyproject.toml','pom.xml','composer.json'}

def included(path):
    return not any(part in IGNORED for part in path.split('/'))

def username(value):
    value=value.strip().lstrip('@')
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?',value) or '--' in value:
        raise ValueError('Enter a GitHub username, not a profile URL.')
    return value

def _date(value):
    if not value:return None
    return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).replace(tzinfo=None)

class GitHubClient:
    def __init__(self, token=None, session=None):
        self.session=session or requests.Session()
        token=get_settings().github_token if token is None else token
        self.session.headers.update({'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'GitHire-academic-prototype'})
        if token:self.session.headers['Authorization']=f'Bearer {token}'
        self.remaining=None

    def _get(self,path,params=None):
        for attempt in range(3):
            try:
                response=self.session.get('https://api.github.com'+path,params=params,timeout=(10,35))
            except requests.RequestException as exc:
                if attempt<2:
                    time.sleep(attempt+1);continue
                raise GitHubError('Could not reach GitHub. Check your connection and retry.') from exc
            self.remaining=response.headers.get('X-RateLimit-Remaining',self.remaining)
            if response.status_code in (403,429):
                try:message=response.json().get('message','')
                except ValueError:message=''
                if response.status_code==429 or self.remaining=='0' or 'rate limit' in message.lower():
                    reset=response.headers.get('X-RateLimit-Reset')
                    when=datetime.fromtimestamp(int(reset),timezone.utc).strftime('%H:%M UTC') if reset and reset.isdigit() else 'the reset time shown in your GitHub account'
                    raise RateLimitError(f'GitHub rate limit reached. Retry after {when}. Add GITHUB_TOKEN in .env for a higher allowance.')
                raise GitHubError('GitHub denied access. Check your token permissions or account restrictions.')
            if response.status_code==404:raise GitHubError('GitHub profile or public repository was not found.')
            if response.status_code==409 and '/git/trees/' in path:return {'tree':[],'truncated':False}
            if response.status_code==401:raise GitHubError('GitHub token is invalid or expired. Update GITHUB_TOKEN.')
            if response.status_code>=500 and attempt<2:
                time.sleep(attempt+1);continue
            if not response.ok:raise GitHubError(f'GitHub returned HTTP {response.status_code}. Please retry.')
            try:return response.json()
            except ValueError as exc:raise GitHubError('GitHub returned an invalid response.') from exc
        raise GitHubError('GitHub is temporarily unavailable.')

    def search(self,query):
        if not query.strip():return []
        data=self._get('/search/users',{'q':query.strip()+' type:user','per_page':12})
        return [{'username':r['login'],'url':r['html_url'],'avatar':r['avatar_url']} for r in data.get('items',[])]

    def profile(self,value):
        value=username(value)
        raw=self._get('/users/'+quote(value,safe=''))
        if raw.get('type')!='User':raise GitHubError('Select an individual developer account, not an organization.')
        return {'github_username':raw['login'],'display_name':raw.get('name'),'bio':raw.get('bio'),
                'location':raw.get('location'),'public_repos':raw.get('public_repos',0),'followers':raw.get('followers',0)}

    def active_repositories(self,value,limit=15):
        # GitHub sorts *all* public repositories before pagination. Stop after the
        # newest 15 non-forks, rather than accidentally sorting only page one.
        value=username(value);repos=[];page=1
        while len(repos)<limit:
            batch=self._get('/users/'+quote(value,safe='')+'/repos',{'per_page':100,'page':page,'sort':'pushed','direction':'desc','type':'owner'})
            if not isinstance(batch,list):raise GitHubError('Unexpected repository response.')
            repos.extend(r for r in batch if not r.get('fork') and not r.get('private'))
            if len(batch)<100:break
            page+=1
            if page>20:raise GitHubError('Too many fork-only repository pages. Scan a smaller account for this prototype.')
        return repos[:limit]

    def inspect_repository(self,owner,raw):
        name=raw['name'];branch=raw.get('default_branch') or 'main'
        base=f'/repos/{quote(owner,safe="")}/{quote(name,safe="")}'
        languages=self._get(base+'/languages')
        tree=self._get(base+'/git/trees/'+quote(branch,safe=''),{'recursive':1})
        if tree.get('truncated'):
            raise GitHubError(f'{name}: GitHub truncated its file tree. Scan was not saved; use an account with smaller repositories.')
        files=[f for f in tree.get('tree',[]) if f.get('type')=='blob' and included(f['path'])]
        manifests={}
        # Nested monorepo manifests are supported. Large counts fail explicitly
        # rather than being silently ignored and producing misleading evidence.
        key_files=[f for f in files if f['path'].split('/')[-1] in MANIFESTS]
        if len(key_files)>30:raise GitHubError(f'{name}: more than 30 manifests; outside this prototype scan limit.')
        for file in key_files:
            if file.get('size',0)>200_000:raise GitHubError(f'{name}: manifest exceeds 200 KB scan limit.')
            blob=self._get(base+'/git/blobs/'+quote(file['sha'],safe=''))
            if blob.get('encoding')!='base64':raise GitHubError(f'{name}: unsupported manifest encoding.')
            manifests[file['path']]=base64.b64decode(blob.get('content','')).decode('utf-8',errors='replace')
        return {
            'github_repo_id':int(raw['id']),'repo_name':name,'html_url':raw['html_url'],
            'default_branch':branch,'stars_count':raw.get('stargazers_count',0),'forks_count':raw.get('forks_count',0),
            'last_pushed_at':_date(raw.get('pushed_at')),'created_at':_date(raw.get('created_at')),
            'languages':[{'language_name':k,'byte_count':int(v)} for k,v in languages.items()],
            'files':[f['path'] for f in files],'manifests':manifests,
        }

    def scan(self,value,progress=None):
        profile=self.profile(value);raw=self.active_repositories(profile['github_username'])
        repos=[]
        for i,repo in enumerate(raw):
            if progress:progress(i,len(raw),repo['name'])
            repos.append(self.inspect_repository(profile['github_username'],repo))
        return {'profile':profile,'repositories':repos,'remaining':self.remaining}
