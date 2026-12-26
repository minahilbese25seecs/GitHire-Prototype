"""One short-lived connection per operation; all resources close on failure."""
from contextlib import contextmanager
import mysql.connector
from database.member_4_integration.settings import get_settings

class RecordNotFoundError(LookupError):
    """The record does not exist or is outside this recruiter's scope."""

@contextmanager
def connection():
    conn = mysql.connector.connect(**get_settings().mysql_options())
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SET time_zone = '+00:00'")
            cursor.execute("SET SESSION sql_mode = 'STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION,ONLY_FULL_GROUP_BY'")
        finally:
            cursor.close()
        yield conn
    finally:
        if conn.is_connected():
            conn.rollback()
            conn.close()

@contextmanager
def transaction():
    with connection() as conn:
        try:
            conn.start_transaction()
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

@contextmanager
def dict_cursor(conn):
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
    finally:
        cur.close()

def fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    with connection() as conn, dict_cursor(conn) as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def fetch_one(sql: str, params: tuple = ()) -> dict | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None

def require_requisition(cur, recruiter_id: int, req_id: int) -> dict:
    cur.execute("SELECT * FROM job_requisitions WHERE req_id=%s AND recruiter_id=%s FOR UPDATE", (req_id, recruiter_id))
    row = cur.fetchone()
    if row is None:
        raise RecordNotFoundError("Requisition not found.")
    return row

def require_application(cur, recruiter_id: int, app_id: int) -> dict:
    cur.execute("SELECT a.* FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id WHERE a.app_id=%s AND j.recruiter_id=%s FOR UPDATE", (app_id, recruiter_id))
    row = cur.fetchone()
    if row is None:
        raise RecordNotFoundError("Application not found.")
    return row


def database_health() -> dict:
    return fetch_one("SELECT VERSION() AS version")