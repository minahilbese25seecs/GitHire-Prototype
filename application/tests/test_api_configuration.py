from pathlib import Path
import os
import shutil
import subprocess
import sys
from unittest.mock import Mock, patch
from application.config import settings
from application.services.github_client import GitHubClient
from application import runtime


def test_application_env_supplies_keys_and_wins_over_root(tmp_path, monkeypatch):
    app = tmp_path / 'application'
    app.mkdir()
    (app / '.env').write_text('APP_STORAGE=local\nGITHUB_TOKEN="test-github-key"\nAI_PROVIDER=openai\nAI_API_KEY="test-ai-key"\nAI_MODEL=test-model\n')
    (tmp_path / '.env').write_text('GITHUB_TOKEN=old-root-key\nAI_API_KEY=old-root-key\n')
    for key in ('APP_STORAGE', 'GITHUB_TOKEN', 'AI_PROVIDER', 'AI_API_KEY', 'AI_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(settings, 'PROJECT_ROOT', app)
    monkeypatch.setattr(settings, 'REPOSITORY_ROOT', tmp_path)
    settings.get_settings.cache_clear()
    try:
        config = settings.get_settings()
        assert config.github_token == 'test-github-key'
        assert config.ai_api_key == 'test-ai-key'
        assert settings.storage_backend() == 'local'
        assert 'test-ai-key' not in repr(config)
        session = Mock(headers={})
        session.get.return_value = Mock(status_code=200, ok=True, headers={})
        session.get.return_value.json.return_value = {'type': 'User', 'login': 'another-person'}
        client = GitHubClient(session=session)
        assert session.headers['Authorization'] == 'Bearer test-github-key'
        assert client.profile('another-person')['github_username'] == 'another-person'
        assert session.get.call_args.args[0] == 'https://api.github.com/users/another-person'
    finally:
        settings.get_settings.cache_clear()


def test_application_runs_with_database_absent_and_mysql_blocked(tmp_path):
    source = Path(__file__).resolve().parents[1]
    target = tmp_path / 'application'
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', 'data', '.env'))
    (target / '.env').write_text('APP_STORAGE=local\nGITHUB_TOKEN=\nAI_API_KEY=\n')
    code = '''
import importlib.abc
import sys
class BlockDatabase(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'database' or fullname.startswith('database.') or fullname == 'mysql' or fullname.startswith('mysql.'):
            raise ModuleNotFoundError('Blocked standalone dependency', name=fullname)
sys.meta_path.insert(0, BlockDatabase())
from application.config.settings import storage_backend
assert storage_backend() == 'local'
from application.services.recruitment_service import register, authenticate, Workspace
register('Standalone Recruiter', 'standalone@example.test', 'Strong-password-123')
ws = Workspace(authenticate('standalone@example.test', 'Strong-password-123'))
ws.create_job('Python developer', 'Backend', [])
assert len(ws.jobs()) == 1
from streamlit.testing.v1 import AppTest
app = AppTest.from_file('application/app.py', default_timeout=30).run()
assert not app.exception, [e.message for e in app.exception]
assert not app.error
assert app.text_input(key='login_email')
assert not any(x == 'mysql' or x.startswith('mysql.') or x == 'database' or x.startswith('database.') for x in sys.modules)
'''
    environment = {key: value for key, value in os.environ.items() if key not in {'APP_STORAGE', 'GITHUB_TOKEN', 'AI_PROVIDER', 'AI_API_KEY', 'AI_MODEL'}}
    environment['APP_DATA_DIR'] = str(tmp_path / 'local-data')
    result = subprocess.run([sys.executable, '-c', code], cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=50)
    assert result.returncode == 0, result.stdout + result.stderr
