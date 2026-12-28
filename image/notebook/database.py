"""The plugin's own PostgreSQL database."""

import os
import threading
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from typing import LiteralString

import psycopg
from psycopg.rows import dict_row

Database = psycopg.Connection[dict[str, Any]]

# Each runs once, in this order. Never change one that was released: add another.
MIGRATIONS: tuple[LiteralString, ...] = (
    """
    -- The plugin's own data
    CREATE TABLE notes (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        project_id uuid NOT NULL,
        author text NOT NULL,
        text text NOT NULL,
        at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE files (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        project_id uuid NOT NULL,
        name text NOT NULL,
        content bytea NOT NULL,
        at timestamptz NOT NULL DEFAULT now()
    );

    -- What the platform told
    CREATE TABLE events (
        id uuid PRIMARY KEY,
        type text NOT NULL,
        project_id uuid,
        data jsonb NOT NULL,
        times int NOT NULL DEFAULT 1,
        received_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE users (id uuid PRIMARY KEY, username text NOT NULL, full_name text NOT NULL, is_active bool NOT NULL);
    CREATE TABLE projects (id uuid PRIMARY KEY, identifier text NOT NULL, name text NOT NULL);
    CREATE TABLE members (
        project_id uuid REFERENCES projects ON DELETE CASCADE,
        user_id uuid,
        username text NOT NULL,
        role text NOT NULL,
        PRIMARY KEY (project_id, user_id)
    );
    """,
)

# The platform allows the plugin 10 connections, and for a while two containers share them
# Each use opens a connection. If the milliseconds that takes ever matter, use psycopg_pool
_places = threading.BoundedSemaphore(4)


@contextmanager
def connect() -> Generator[Database]:
    """One transaction: committed at the end, undone by an exception."""
    url = os.environ["DEVOPS_PLUGIN_DATABASE_URL"]
    with _places, Database.connect(url, row_factory=dict_row, connect_timeout=10) as db:
        yield db


def migrate() -> None:
    """All or nothing, so that a start that fails can be repeated."""
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(1)")  # after new settings a second container starts next to this one
        db.execute("CREATE TABLE IF NOT EXISTS migrations (number int PRIMARY KEY)")
        done = len(db.execute("SELECT number FROM migrations").fetchall())
        if done > len(MIGRATIONS):
            raise SystemExit(
                "The database is of a newer version of this plugin: choose a backup when you install this one"
            )
        for number, migration in enumerate(MIGRATIONS[done:], start=done + 1):
            db.execute(migration)
            db.execute("INSERT INTO migrations VALUES (%s)", [number])
