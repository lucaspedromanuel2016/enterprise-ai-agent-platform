import os
import sqlite3
from contextlib import contextmanager

from fixtures import POLICIES


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS policies (
        id TEXT PRIMARY KEY, tenant TEXT, audience TEXT, keywords TEXT, body TEXT)""",
    """CREATE TABLE IF NOT EXISTS requests (
        id TEXT PRIMARY KEY, tenant TEXT NOT NULL, owner TEXT NOT NULL,
        asset TEXT NOT NULL, issue TEXT NOT NULL, status TEXT NOT NULL,
        reviewer TEXT, ticket TEXT UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS audit (
        id TEXT PRIMARY KEY, request_id TEXT NOT NULL, actor TEXT NOT NULL,
        event TEXT NOT NULL, occurred_at TEXT NOT NULL)""",
)


class Database:
    def __init__(self, connection, postgres):
        self.connection = connection
        self.postgres = postgres

    def execute(self, statement, parameters=()):
        if self.postgres:
            statement = statement.replace("?", "%s")
        return self.connection.execute(statement, parameters)


@contextmanager
def db():
    dsn = os.getenv("DATABASE_URL")
    if dsn:
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5)
    else:
        connection = sqlite3.connect(os.getenv("DEMO_DB", "demo.sqlite3"))
        connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield Database(connection, bool(dsn))
    finally:
        connection.close()


def initialize():
    with db() as sql:
        for statement in SCHEMA:
            sql.execute(statement)
        for policy in POLICIES:
            sql.execute("INSERT INTO policies VALUES (?, ?, ?, ?, ?) ON CONFLICT (id) DO NOTHING", policy)
