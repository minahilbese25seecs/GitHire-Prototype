"""Recruiter registration and constant-time PBKDF2 password verification."""
import hashlib
import hmac
import secrets
from mysql.connector import IntegrityError
from database.member_4_integration.connection import transaction, dict_cursor, fetch_one

_ITERATIONS = 600_000
_DUMMY_SALT = b'githire-login-timing'

class EmailAlreadyRegisteredError(ValueError):
    """A recruiter with this email already exists."""

def _email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or value.count('@') != 1 or any(c.isspace() for c in value):
        raise ValueError("Enter a valid email address.")
    local, domain = value.split('@')
    if not local or '.' not in domain or domain.startswith('.') or domain.endswith('.'):
        raise ValueError("Enter a valid email address.")
    return value

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, _ITERATIONS)
    return f'pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}'

def _verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds, salt, expected = encoded.split('$')
        iterations = int(rounds)
        if scheme != 'pbkdf2_sha256' or not 100_000 <= iterations <= 2_000_000:
            return False
        actual = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), iterations)
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False

def register(full_name: str, email: str, password: str) -> dict:
    name = full_name.strip()
    email = _email(email)
    if not name or len(name) > 150:
        raise ValueError("Name must contain 1–150 characters.")
    if not 10 <= len(password) <= 1024:
        raise ValueError("Password must contain 10–1024 characters.")
    password_hash = _hash_password(password)
    try:
        with transaction() as conn, dict_cursor(conn) as cur:
            cur.execute("INSERT INTO recruiters (full_name,email,password_hash) VALUES (%s,%s,%s)", (name,email,password_hash))
            recruiter_id = cur.lastrowid
    except IntegrityError as exc:
        if exc.errno == 1062:
            raise EmailAlreadyRegisteredError("This email is already registered.") from exc
        raise
    return {"recruiter_id": recruiter_id, "full_name": name, "email": email}

def authenticate(email: str, password: str) -> dict | None:
    if len(password) > 1024:
        return None
    try:
        email = _email(email)
    except ValueError:
        return None
    row = fetch_one("SELECT recruiter_id,full_name,email,password_hash FROM recruiters WHERE email=%s", (email,))
    if row is None:
        hashlib.pbkdf2_hmac('sha256', password.encode(), _DUMMY_SALT, _ITERATIONS)
        return None
    if not _verify_password(password, row.pop('password_hash')):
        return None
    return row

def get_recruiter(recruiter_id: int) -> dict | None:
    return fetch_one("SELECT recruiter_id,full_name,email,created_at FROM recruiters WHERE recruiter_id=%s", (recruiter_id,))
