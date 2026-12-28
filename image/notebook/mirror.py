"""Keeps the plugin's copy of the platform's users, projects and members. A plugin that
makes accounts in another system would do that here."""

import logging
import threading
import time
from typing import Any

from psycopg.types.json import Jsonb

from .database import Database
from .database import connect
from .devops import ApiError
from .devops import call
from .devops import plugin_token

logger = logging.getLogger(__name__)

# Seconds between two comparisons. The second one is soon: an update is only installed once its container is healthy,
# and until then its tokens have the scopes and projects of the version before.
WAIT = (60, 6 * 3600)

_lock = threading.Lock()  # else a comparison could overwrite what an event brought meanwhile
last_comparison = "not finished yet"


def _get(path: str) -> Any:
    """None if it is gone (404), or the plugin may not see it (any more)."""
    try:
        return call("GET", path, plugin_token())
    except ApiError as error:
        if error.status in {403, 404}:
            return None
        raise


def _store_user(db: Database, user: dict[str, Any]) -> None:
    db.execute(
        """INSERT INTO users VALUES (%(id)s, %(username)s, %(full_name)s, %(is_active)s) ON CONFLICT (id) DO UPDATE
        SET username = excluded.username, full_name = excluded.full_name, is_active = excluded.is_active""",
        user,
    )


def _store_project(db: Database, project: dict[str, Any], members: list[dict[str, Any]]) -> None:
    db.execute("DELETE FROM projects WHERE id = %(id)s", project)
    db.execute("INSERT INTO projects VALUES (%(id)s, %(identifier)s, %(name)s)", project)
    for member in members:
        db.execute(
            "INSERT INTO members VALUES (%(project_id)s, %(user_id)s, %(username)s, %(role)s)",
            member | {"project_id": project["id"]},
        )


def compare() -> None:
    """Take everything over anew. Nothing is written before all requests have succeeded."""
    global last_comparison
    with _lock:
        users = _get("/v3/plugins/users?all=true")  # None: not approved for all projects
        projects = call("GET", "/v3/plugins/projects?all=true", plugin_token())
        members = {
            project["id"]: _get(f"/v3/plugins/projects/{project['id']}/members?all=true") for project in projects
        }
        with connect() as db:
            db.execute("DELETE FROM users")
            db.execute("DELETE FROM projects")
            for user in users or ():
                _store_user(db, user)
            for project in projects:
                if members[project["id"]] is not None:  # else it was deleted meanwhile
                    _store_project(db, project, members[project["id"]])
    of_users = "the plugin may not read users" if users is None else f"{len(users)} users"
    last_comparison = f"{time.strftime('%F %T', time.gmtime())} UTC: {len(projects)} projects, {of_users}"
    logger.info("Compared with the platform, %s", last_comparison)


def compare_for_ever() -> None:
    waits = iter(WAIT)
    while True:
        try:
            compare()
        except Exception:  # whatever it is, the service goes on without
            logger.exception("Could not compare with the platform, tried again in a minute")
            time.sleep(60)
        else:
            time.sleep(next(waits, WAIT[-1]))


def receive(event: dict[str, Any]) -> None:
    """Handle an event once. Raises if it cannot be handled: nothing is stored then, and the platform sends it again.

    Whatever the event says, the api is asked how it is now: an event can be older than what is known already.
    """
    with _lock, connect() as db:
        query = """INSERT INTO events (id, type, project_id, data) VALUES (%s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET times = events.times + 1 RETURNING times"""
        row = db.execute(query, [event["id"], event["type"], event.get("project_id"), Jsonb(event)]).fetchone()
        if row and row["times"] > 1:
            logger.info("%s %s came again, nothing to do", event["type"], event["id"])
            return
        if event["type"].startswith("user."):
            _refresh_user(db, event["user_id"])
        elif event["type"] != "report.completed":
            _refresh_project(db, event["project_id"])
        if event["type"] == "project.deleted":
            db.execute("DELETE FROM notes WHERE project_id = %(project_id)s", event)
            db.execute("DELETE FROM files WHERE project_id = %(project_id)s", event)
    logger.info("Handled %s %s", event["type"], event["id"])


def _refresh_user(db: Database, user_id: str) -> None:
    user = _get(f"/v3/plugins/users/{user_id}")
    if user is None:
        db.execute("DELETE FROM users WHERE id = %s", [user_id])
    else:
        _store_user(db, user)


def _refresh_project(db: Database, project_id: str) -> None:
    project = _get(f"/v3/plugins/projects/{project_id}")
    members = _get(f"/v3/plugins/projects/{project_id}/members?all=true")
    if project is None or members is None:
        db.execute("DELETE FROM projects WHERE id = %s", [project_id])
    else:
        _store_project(db, project, members)
