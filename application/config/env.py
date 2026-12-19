"""Read simple project .env settings without a third-party dependency."""
import os
from pathlib import Path
import re


def load_dotenv(path):
    path = Path(path)
    if not path.is_file():
        return
    for number, raw in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[7:].lstrip()
        key, separator, value = line.partition('=')
        key = key.strip()
        if not separator or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
            raise ValueError(f'Invalid .env assignment on line {number}.')
        value = value.strip()
        if value[:1] in {'"', "'"}:
            quote = value[0]
            pattern = r'^"((?:\\.|[^"\\])*)"\s*(?:#.*)?$' if quote == '"' else r"^'([^']*)'\s*(?:#.*)?$"
            match = re.fullmatch(pattern, value)
            if match is None:
                raise ValueError(f'Unclosed or invalid quoted .env value on line {number}.')
            value = match.group(1)
            if quote == '"':
                escapes = {'n': '\n', 'r': '\r', 't': '\t', '\\': '\\', '"': '"'}
                value = re.sub(r'\\([nrt\\"])', lambda m: escapes[m.group(1)], value)
        else:
            value = re.split(r'\s+#', value, maxsplit=1)[0].rstrip()
        # An explicit process setting always wins over the file.
        os.environ.setdefault(key, value)
