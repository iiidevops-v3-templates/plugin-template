"""Calls the platform's api."""

import json
import os
import threading
import time
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request
from urllib.request import urlopen

TIMEOUT_SECONDS = 10


class ApiError(Exception):
    """The platform refused. ``code`` says why, where the documentation names one."""

    def __init__(self, status: int, code: str, detail: str) -> None:
        super().__init__(f"The platform answered {status} {code}: {detail}")
        self.status = status
        self.code = code


def call(method: str, path: str, token: str, body: Any = None) -> Any:
    """The ``data`` of the answer. ``body`` is sent as JSON, or as it is if it is bytes."""
    headers = {"Authorization": f"Bearer {token}"}
    if body is not None:
        headers["Content-Type"] = "application/octet-stream" if isinstance(body, bytes) else "application/json"
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
    request = Request(os.environ["DEVOPS_API"] + path, body, headers, method=method)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            content = response.read()
    except HTTPError as error:
        raise _api_error(error.code, error.read()) from None
    return json.loads(content)["data"] if content else None


def _api_error(status: int, content: bytes) -> ApiError:
    try:
        problem = json.loads(content)
    except ValueError:  # from a proxy in between
        problem = {}
    parameters = problem.get("parameters") or {}
    return ApiError(status, parameters.get("code") or parameters.get("reason") or "", problem.get("detail", ""))


_token = ""
_renew_at = 0.0
_lock = threading.Lock()


def plugin_token() -> str:
    """For the service: the token of the plugin alone. It lasts 5 minutes, so do not keep it."""
    global _token, _renew_at
    with _lock:
        if time.monotonic() > _renew_at:
            answer = call("POST", "/v3/plugins/token", os.environ["DEVOPS_PLUGIN_CREDENTIAL"])
            _token, _renew_at = answer["token"], time.monotonic() + answer["expires_in"] - 60
        return _token
