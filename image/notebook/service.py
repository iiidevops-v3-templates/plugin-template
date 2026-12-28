"""The service: answers the plugin's page and takes the platform's events."""

import hmac
import json
import logging
import os
import re
import signal
import sys
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from typing import Any
from typing import NamedTuple
from urllib.parse import parse_qs

from . import mirror
from .database import connect
from .database import migrate
from .devops import ApiError
from .devops import call

logger = logging.getLogger(__name__)

PORT = 8080  # as in plugin.yaml
MAX_TEXT = 2000
# The platform lets 50 MB through. All of it is in memory here, and that of several requests at once adds up: a plugin
# that takes large files should pass them on in pieces.
MAX_BYTES = 10 * 2**20


class RefusedError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


class Call(NamedTuple):
    """A request that comes from the platform. It has checked the user, and on a project's route the project."""

    project: str  # of X-DevOps-Project-Id, never of the path
    token: str  # stands for the user, for as long as this request
    query: dict[str, list[str]]
    body: bytes
    parts: tuple[str, ...]  # what is variable in the path

    def json(self) -> dict[str, Any]:
        try:
            data = json.loads(self.body)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise RefusedError(400, "The body must be a JSON object")
        return data


def settings() -> dict[str, Any]:
    """New settings come with a new container."""
    return json.loads(os.environ["DEVOPS_PLUGIN_SETTINGS"])


# --- answers --- #


def me(request: Call) -> Any:
    """What the platform says about the user, asked with the user's token."""
    user = call("GET", "/v3/me", request.token)
    return {key: user[key] for key in ("username", "full_name", "is_superuser")}


def overview(request: Call) -> Any:
    with connect() as db:
        members = db.execute(
            "SELECT username, role FROM members WHERE project_id = %s ORDER BY username", [request.project]
        ).fetchall()
        events = db.execute(
            """SELECT id, type, times, received_at, data FROM events WHERE project_id = %s
            ORDER BY received_at DESC LIMIT 50""",
            [request.project],
        ).fetchall()
    return {
        "version": os.environ["PLUGIN_VERSION"],
        "greeting": settings()["greeting"],
        "has_password": bool(settings()["password"]),  # never the password itself
        "comparison": mirror.last_comparison,
        "members": members,
        "events": events,
    }


def list_notes(request: Call) -> Any:
    with connect() as db:
        query = "SELECT id, author, text, at FROM notes WHERE project_id = %s ORDER BY id DESC LIMIT 100"
        return db.execute(query, [request.project]).fetchall()


def add_note(request: Call) -> Any:
    text = request.json().get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT or "\0" in text:
        raise RefusedError(422, f"text must have 1 to {MAX_TEXT} characters")
    author = me(request)["username"]
    with connect() as db:
        query = "INSERT INTO notes (project_id, author, text) VALUES (%s, %s, %s) RETURNING id"
        return db.execute(query, [request.project, author, text]).fetchone()


def list_files(request: Call) -> Any:
    with connect() as db:
        query = """SELECT id, name, octet_length(content) AS size, at FROM files WHERE project_id = %s
            ORDER BY id DESC LIMIT 100"""
        return db.execute(query, [request.project]).fetchall()


def add_file(request: Call) -> Any:
    """The body is the file. A page cannot send a form."""
    [name] = request.query.get("name", [""])[:1]
    if not 0 < len(name) <= 150 or "\0" in name:
        raise RefusedError(422, "name must have 1 to 150 characters")
    with connect() as db:
        query = "INSERT INTO files (project_id, name, content) VALUES (%s, %s, %s) RETURNING id"
        return db.execute(query, [request.project, name, request.body]).fetchone()


def get_file(request: Call) -> Any:
    with connect() as db:
        query = "SELECT content FROM files WHERE id = %s AND project_id = %s"  # another project's is not found
        row = db.execute(query, [request.parts[0], request.project]).fetchone()
    if row is None:
        raise RefusedError(404, "No such file")
    return row["content"]


def all_events(request: Call) -> Any:
    """Also those of users and of other projects. The route lets everybody in, so who may see this is asked here."""
    if not me(request)["is_superuser"]:
        raise RefusedError(403, "Only for system administrators")
    with connect() as db:
        query = "SELECT id, type, times, received_at, data FROM events ORDER BY received_at DESC LIMIT 100"
        return db.execute(query).fetchall()


def take_event(request: Call) -> Any:
    mirror.receive(request.json())
    return {}


# The platform's key opens all of them; its `routes` decide what a user reaches. /events is in none
ROUTES: tuple[tuple[str, str, Callable[[Call], Any]], ...] = (
    ("POST", "/events", take_event),
    ("GET", "/me", me),
    ("GET", "/received-events", all_events),
    ("GET", "/projects/[^/]+/overview", overview),
    ("GET", "/projects/[^/]+/notes", list_notes),
    ("POST", "/projects/[^/]+/notes", add_note),
    ("GET", "/projects/[^/]+/files", list_files),
    ("POST", "/projects/[^/]+/files", add_file),
    ("GET", "/projects/[^/]+/files/([0-9]{1,18})", get_file),
)


# --- HTTP --- #


class Handler(BaseHTTPRequestHandler):
    timeout = 60  # seconds without a byte

    def do_GET(self) -> None:
        self._answer()

    def do_POST(self) -> None:
        self._answer()

    def _answer(self) -> None:
        path, _, query = self.path.partition("?")
        if path == "/health":  # comes without the key; that this runs says that the database is ready
            self._send(200, b"ok", "text/plain")
            return
        try:
            answer = self._call(path, query)
        except RefusedError as refusal:
            self._send_json(refusal.status, {"message": str(refusal)})
        except Exception as error:
            logger.exception("%s %s failed", self.command, path)
            message = str(error) if isinstance(error, ApiError) else "Failed, see the log of the plugin's service"
            self._send_json(500, {"message": message})
        else:
            if isinstance(answer, bytes):
                self._send(200, answer, "application/octet-stream")
            else:
                self._send_json(200, answer)

    def _call(self, path: str, query: str) -> Any:
        key = self.headers.get("X-DevOps-Plugin-Key", "")
        if not hmac.compare_digest(key.encode(), os.environ["DEVOPS_PLUGIN_REQUEST_KEY"].encode()):
            raise RefusedError(403, "Only the platform may call this")  # other plugins' containers can reach it too
        body = self._body()
        for method, pattern, answer in ROUTES:
            if method == self.command and (found := re.fullmatch(pattern, path)):
                return answer(
                    Call(
                        project=self.headers.get("X-DevOps-Project-Id", ""),
                        token=self.headers.get("Authorization", "").removeprefix("Bearer "),
                        query=parse_qs(query),
                        body=body,
                        parts=found.groups(),
                    )
                )
        raise RefusedError(404, "No such path")

    def _body(self) -> bytes:
        if "Transfer-Encoding" in self.headers:  # http.server does not decode it; the ui sends the length
            raise RefusedError(411, "Content-Length is required")
        size = max(0, int(self.headers.get("Content-Length", 0)))
        if size <= MAX_BYTES:
            return self.rfile.read(size)
        while size > 0 and (chunk := self.rfile.read(min(size, 2**16))):  # the answer is only read after all is sent
            size -= len(chunk)
        raise RefusedError(413, f"More than {MAX_BYTES} bytes")

    def _send_json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(data, default=str).encode(), "application/json")

    def _send(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        if self.path != "/health":  # that comes every minute, and says nothing
            super().log_request(code, size)


def main() -> None:
    migrate()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # the first process of a container ignores it otherwise
    threading.Thread(target=mirror.compare_for_ever, daemon=True).start()
    logger.info("Version %s serves on port %s", os.environ["PLUGIN_VERSION"], PORT)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
