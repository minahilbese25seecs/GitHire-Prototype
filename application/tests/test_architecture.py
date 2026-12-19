import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_application_has_no_sql_execution_or_database_driver_imports_in_services():
    for folder in ('ui', 'services'):
        for path in (ROOT / 'application' / folder).glob('*.py'):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    assert node.func.attr not in {'execute', 'executemany', 'callproc'}, path
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    assert not re.match(r'^\s*(SELECT\s+.+\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)', node.value, re.I | re.S), path






def test_runtime_has_no_demo_route_or_import():
    for folder in ('ui', 'services'):
        for path in (ROOT / 'application' / folder).glob('*.py'):
            assert 'ws.demo' not in path.read_text()
            assert 'tests.fixtures' not in path.read_text()
    text = (ROOT / 'application/app.py').read_text()
    assert 'DemoWorkspace' not in text
    assert 'workspace_mode' not in text
