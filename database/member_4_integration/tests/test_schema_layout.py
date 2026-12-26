import ast
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]

def test_all_original_tables_exist_once_under_database():
    text = '\n'.join(p.read_text() for p in (ROOT / 'database').rglob('schema.sql'))
    tables = re.findall(r'CREATE TABLE (\w+)', text)
    assert len(tables) == len(set(tables)) == 13
    assert 'idx_app_req_stage' in text and 'uq_detection' in text
    assert not re.search(r'^\s*\w+\s+JSON\b', text, re.M | re.I)

def test_database_can_be_imported_without_application():
    for path in (ROOT / 'database').rglob('*.py'):
        if 'tests' in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                assert not (node.module or '').startswith('application'), path
