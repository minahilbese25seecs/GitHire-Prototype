"""Local account validation and password hashing; no database driver."""
import hashlib
import hmac
import secrets
_ITERATIONS = 600_000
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

