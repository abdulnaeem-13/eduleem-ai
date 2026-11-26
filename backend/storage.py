"""SQLite locally and Cloud SQL PostgreSQL on Google Cloud."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL")
PATH = Path(os.getenv("DATA_DIR", "data")) / "platform.sqlite"
SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS people (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, course TEXT NOT NULL, level TEXT NOT NULL, cohort TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, owner TEXT NOT NULL, expiry BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS quizzes (id TEXT PRIMARY KEY, owner TEXT NOT NULL, course TEXT NOT NULL, topic TEXT NOT NULL, questions TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attempts (id TEXT PRIMARY KEY, owner TEXT NOT NULL, course TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL, detail TEXT NOT NULL, created BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS interviews (id TEXT PRIMARY KEY, owner TEXT NOT NULL, course TEXT NOT NULL, topic TEXT NOT NULL, prompt TEXT NOT NULL, reference TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS attempts_owner ON attempts(owner,course,created);
"""


POSTGRES_SCHEMA = SQLITE_SCHEMA + """
CREATE TABLE IF NOT EXISTS course_chunks (
    id TEXT PRIMARY KEY,
    course TEXT NOT NULL,
    topic TEXT NOT NULL,
    data JSONB NOT NULL,
    embedding vector(768) NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_course_topic ON course_chunks(course, topic);
"""


class PostgresConnection:
    """Preserve the existing DB API and positional parameters for platform queries."""
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, parameters=()):
        import psycopg
        try:
            return self.connection.execute(sql.replace("?", "%s"), parameters)
        except psycopg.errors.UniqueViolation as error:
            # API callers already translate duplicate writes into HTTP 409.
            raise sqlite3.IntegrityError("Record already exists") from error

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


@contextmanager
def db():
    if DATABASE_URL:
        import psycopg
        conn = PostgresConnection(psycopg.connect(DATABASE_URL, connect_timeout=10))
    else:
        PATH.parent.mkdir(parents=True,exist_ok=True)
        conn = sqlite3.connect(PATH,timeout=15)
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def rows(conn, sql, *args):
    cursor = conn.execute(sql,args)
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns,row)) for row in cursor.fetchall()]


def one(conn,sql,*args):
    result = rows(conn,sql,*args)
    return result[0] if result else None


def init():
    with db() as conn:
        if DATABASE_URL:
            conn.execute("SELECT pg_advisory_xact_lock(842910)")
            for statement in POSTGRES_SCHEMA.split(";"):
                if statement.strip():
                    conn.execute(statement)
        else:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SQLITE_SCHEMA)

