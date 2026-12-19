"""Small local JSON store with locked reads and atomic file replacement."""
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
import threading

_LOCK = threading.RLock()
_THREAD = threading.local()


def _encode(value):
    if isinstance(value, datetime):
        return {'__githire_datetime__': value.isoformat()}
    raise TypeError('Unsupported local record value.')


def _decode(value):
    if set(value) == {'__githire_datetime__'}:
        return datetime.fromisoformat(value['__githire_datetime__'])
    return value


class Store:
    def __init__(self, path=None):
        folder = Path(os.getenv('APP_DATA_DIR', str(Path(__file__).resolve().parents[1] / 'data')))
        self.path = Path(path) if path else folder / 'workspace.json'
        self.path = self.path.resolve()

    def _read(self):
        if not self.path.exists():
            return dict(version=1, counters={}, recruiters={}, jobs={}, candidates={},
                        applications={}, notes={}, audits={}, drafts={})
        try:
            value = json.loads(self.path.read_text(encoding='utf-8'), object_hook=_decode)
            if value['version'] != 1 or not all(isinstance(value.get(k), dict) for k in
                    ('counters', 'recruiters', 'jobs', 'candidates', 'applications', 'notes', 'audits', 'drafts')):
                raise ValueError()
            return value
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError('The local workspace file is invalid. Restore its backup; it has not been overwritten.') from exc

    def _write(self, data):
        descriptor, filename = tempfile.mkstemp(prefix='workspace-', suffix='.tmp', dir=self.path.parent)
        try:
            with os.fdopen(descriptor, 'w', encoding='utf-8') as target:
                json.dump(data, target, default=_encode, ensure_ascii=False)
                target.flush()
                os.fsync(target.fileno())
            os.replace(filename, self.path)
        finally:
            if os.path.exists(filename):
                os.unlink(filename)

    @contextmanager
    def session(self, write=False):
        key = str(self.path)
        with _LOCK:
            active = getattr(_THREAD, 'stores', {})
            if key in active:
                active[key]['write'] |= write
                yield active[key]['data']
                return
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.with_suffix('.lock').open('a+b') as lock:
                if os.name == 'nt':
                    import msvcrt
                    lock.seek(0, 2)
                    if lock.tell() == 0:
                        lock.write(b'0'); lock.flush()
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                try:
                    state = {'data': self._read(), 'write': write}
                    active[key] = state
                    _THREAD.stores = active
                    try:
                        yield state['data']
                        if state['write']:
                            self._write(state['data'])
                    finally:
                        del active[key]
                finally:
                    if os.name == 'nt':
                        lock.seek(0)
                        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def next_id(data, kind):
    data['counters'][kind] = data['counters'].get(kind, 0) + 1
    return data['counters'][kind]
