"""Start GitHire using this Python interpreter; install missing core packages."""
import argparse
import importlib
from importlib import metadata
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CORE = (
    ('streamlit', 'streamlit>=1.50,<2', 'streamlit', (1, 50)),
    ('plotly', 'plotly>=5.24,<7', 'plotly', (5, 24)),
    ('requests', 'requests>=2.32,<3', 'requests', (2, 32)),
)
if sys.version_info < (3, 11):
    CORE += (('tomli', 'tomli>=2.0,<3', 'tomli', (2, 0)),)


def missing_dependencies():
    missing = []
    from application.config.settings import get_settings, storage_backend
    dependencies = CORE
    if storage_backend() == 'mysql':
        dependencies += (('mysql.connector', 'mysql-connector-python>=9.1,<10', 'mysql-connector-python', (9, 1)),)
    for module, requirement, distribution, minimum in dependencies:
        try:
            importlib.import_module(module)
            parts = re.match(r'^(\d+)\.(\d+)', metadata.version(distribution))
            if parts is None or tuple(map(int, parts.groups())) < minimum:
                missing.append(requirement)
        except (ImportError, metadata.PackageNotFoundError):
            missing.append(requirement)
    return missing


def install_dependencies(missing):
    """Shared by the launcher and direct Streamlit entry point."""
    if missing:
        print('Installing missing core packages for this Python interpreter...', flush=True)
        pip_command = [sys.executable, '-m', 'pip']
        if subprocess.run(pip_command + ['--version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            result = subprocess.run([sys.executable, '-m', 'ensurepip', '--upgrade'])
            if result.returncode:
                print('Could not prepare pip. The Python installer must include pip.')
                return result.returncode
        result = subprocess.run(pip_command + ['install', '--timeout', '120', '--retries', '5', *missing])
        if result.returncode:
            print('Package installation failed. The pip error above is the cause; the app was not started.')
            print('Internet access to the package index is needed for missing packages.')
            return result.returncode
    importlib.invalidate_caches()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Check dependencies and start GitHire.')
    parser.add_argument('--check', action='store_true', help='Check imports without installing packages or opening the app.')
    args = parser.parse_args(argv)
    missing = missing_dependencies()
    if args.check:
        if missing:
            print('Missing or outdated packages: ' + ', '.join(missing))
            return 1
        print('Core dependency check passed.')
        return 0
    result = install_dependencies(missing)
    if result:
        return result
    # A new process sees newly installed dependencies; use the same executable.
    return subprocess.run([sys.executable, '-m', 'streamlit', 'run',
                           str(ROOT / 'app.py')], cwd=ROOT.parent).returncode


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(0)
