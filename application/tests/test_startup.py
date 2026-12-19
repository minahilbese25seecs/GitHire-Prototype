"""Regression checks for the Windows missing-dotenv startup failure."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock
import pytest
import application.runtime as start
from application.config.env import load_dotenv as app_env


@pytest.mark.parametrize('loader', [app_env])
def test_env_loads_passwords_quotes_bom_and_respects_process_settings(tmp_path, monkeypatch, loader):
    for name in ('GH_TEST_PASSWORD', 'GH_TEST_PATH', 'GH_TEST_KEY', 'GH_TEST_VALUE'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('GH_TEST_VALUE', 'process-value')
    env = tmp_path / '.env'
    env.write_text('\ufeff# configuration\nGH_TEST_PASSWORD="a#b$=c" # comment\n'
                   "export GH_TEST_PATH='C:\\Users\\hp'\nGH_TEST_KEY=plain # comment\n"
                   'GH_TEST_VALUE=file-value\n', encoding='utf-8')
    loader(env)
    import os
    assert os.environ['GH_TEST_PASSWORD'] == 'a#b$=c'
    assert os.environ['GH_TEST_PATH'] == r'C:\Users\hp'
    assert os.environ['GH_TEST_KEY'] == 'plain'
    assert os.environ['GH_TEST_VALUE'] == 'process-value'


def test_login_and_both_settings_work_when_dotenv_is_unavailable():
    root = Path(__file__).resolve().parents[2]
    code = '''
import importlib.abc
import sys
class BlockDotenv(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'dotenv' or fullname.startswith('dotenv.'):
            raise ModuleNotFoundError("Blocked for startup regression", name=fullname)
sys.meta_path.insert(0, BlockDotenv())
import application.runtime as start
from application.config.settings import get_settings as app_settings
assert app_settings().ai_provider
from streamlit.testing.v1 import AppTest
app = AppTest.from_file(str(start.ROOT / 'app.py'), default_timeout=30).run()
assert not app.exception, [e.message for e in app.exception]
assert not app.error
assert app.text_input(key='login_email')
assert not any(name == 'dotenv' or name.startswith('dotenv.') for name in sys.modules)
'''
    result = subprocess.run([sys.executable, '-c', code], cwd=root, capture_output=True, text=True, timeout=45)
    assert result.returncode == 0, result.stderr + result.stdout


def test_launcher_installs_missing_packages_with_the_launch_interpreter(monkeypatch):
    monkeypatch.setattr(start, 'missing_dependencies', lambda: ['requests>=2.32,<3'])
    run = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr(start.subprocess, 'run', run)
    assert start.main([]) == 0
    commands = [c.args[0] for c in run.call_args_list]
    assert commands[1][:4] == [sys.executable, '-m', 'pip', 'install']
    assert 'requests>=2.32,<3' in commands[1]
    assert commands[-1][:4] == [sys.executable, '-m', 'streamlit', 'run']
    assert Path(commands[-1][4]).is_file()


def test_failed_package_install_does_not_start_the_app(monkeypatch):
    monkeypatch.setattr(start, 'missing_dependencies', lambda: ['requests>=2.32,<3'])
    run = Mock(side_effect=[Mock(returncode=0), Mock(returncode=1)])
    monkeypatch.setattr(start.subprocess, 'run', run)
    assert start.main([]) == 1
    assert run.call_count == 2


def test_check_does_not_install_or_launch(monkeypatch):
    monkeypatch.setattr(start, 'missing_dependencies', lambda: [])
    run = Mock()
    monkeypatch.setattr(start.subprocess, 'run', run)
    assert start.main(['--check']) == 0
    run.assert_not_called()


@pytest.mark.parametrize('installation_succeeds', [True, False])
def test_direct_streamlit_start_checks_mysql_before_importing_repositories(installation_succeeds):
    root = Path(__file__).resolve().parents[2]
    if not (root / 'database').exists():
        pytest.skip('MySQL startup check belongs to the integrated project.')
    code = '''
import os
os.environ['APP_STORAGE'] = 'mysql'
import importlib.abc
import sys
from types import SimpleNamespace
state = {'missing': True, 'installs': []}
class BlockMysql(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if state['missing'] and (fullname == 'mysql' or fullname.startswith('mysql.')):
            raise ModuleNotFoundError("No module named 'mysql'", name=fullname)
sys.meta_path.insert(0, BlockMysql())
import application.runtime as start
def simulate_installer(command, **kwargs):
    assert command[0] == sys.executable
    if command[1:4] == ['-m', 'pip', 'install']:
        assert 'mysql-connector-python>=9.1,<10' in command
        state['installs'].append(command)
        if INSTALLATION_SUCCEEDS:
            # Simulate the installed distribution in this subprocess only.
            import tempfile
            from pathlib import Path
            state['temp'] = tempfile.TemporaryDirectory()
            path = Path(state['temp'].name)
            (path/'mysql').mkdir()
            (path/'mysql/__init__.py').touch()
            (path/'mysql/connector.py').touch()
            dist = path/'mysql_connector_python-9.2.0.dist-info'
            dist.mkdir()
            (dist/'METADATA').write_text('Name: mysql-connector-python\\nVersion: 9.2.0\\n')
            sys.path.insert(0,str(path))
            state['missing'] = False
            return SimpleNamespace(returncode=0)
        return SimpleNamespace(returncode=1)
    assert command[1:4] == ['-m', 'pip', '--version']
    return SimpleNamespace(returncode=0)
start.subprocess.run = simulate_installer
from streamlit.testing.v1 import AppTest
app = AppTest.from_file(str(start.ROOT / 'app.py'), default_timeout=30).run()
assert state['installs'], 'Direct startup did not attempt to install MySQL connector'
assert not app.exception, [e.message for e in app.exception]
if INSTALLATION_SUCCEEDS:
    assert not app.error
    assert app.text_input(key='login_email')
    assert 'mysql.connector' in sys.modules
else:
    assert app.error
    assert 'could not be installed' in app.error[0].value
    assert 'application.services.recruitment_service' not in sys.modules
'''.replace('INSTALLATION_SUCCEEDS', repr(installation_succeeds))
    result = subprocess.run([sys.executable, '-c', code], cwd=root, capture_output=True, text=True, timeout=45)
    assert result.returncode == 0, result.stderr + result.stdout
