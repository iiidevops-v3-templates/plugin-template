"""The project's repository."""

import logging
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from typing import Self
from urllib.parse import urlsplit

from .devops import ApiError
from .devops import call

logger = logging.getLogger(__name__)

# Gives git the token from the environment: in the URL it would end up in .git/config, as an argument in `ps`
HELPER = (
    '!f() { test "$1" = get && printf "username=%s\\npassword=%s\\n" "$REPOSITORY_USERNAME" "$REPOSITORY_TOKEN"; }; f'
)


def _access() -> dict[str, Any]:
    """GitLab can be slow or away for a moment."""
    for _ in range(10):
        try:
            return call("POST", "/v3/plugins/job/repository", os.environ["DEVOPS_PLUGIN_TOKEN"], {"access": "write"})
        except ApiError as error:
            if error.code not in {"repo_token_pending", "repo_token_failed"}:
                raise
            logger.info("%s; tried again in 30 seconds", error)
        except TimeoutError:
            logger.info("The platform is still asking GitLab for the token")
        time.sleep(30)
    sys.exit("GitLab gave no token")


def _directory() -> Path:
    """The usual one for temporary files if it can be written to. Else in memory, which has 64 MB by default."""
    try:
        return Path(tempfile.mkdtemp())
    except FileNotFoundError:
        return Path(tempfile.mkdtemp(dir="/dev/shm"))


class Repository:
    def __init__(self, path: Path, environment: dict[str, str], trailers: str) -> None:
        self.path = path
        self.environment = environment
        self.trailers = trailers

    @classmethod
    def clone(cls, branch: str | None) -> Self:
        """The last commit of ``branch``, or of the default branch."""
        access = _access()
        url, commit, directory = urlsplit(access["url"]), access["commit"], _directory()
        environment = os.environ | {
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"credential.{url.scheme}://{url.netloc}.helper",  # for no other server
            "GIT_CONFIG_VALUE_0": HELPER,
            "REPOSITORY_USERNAME": access["username"],
            "REPOSITORY_TOKEN": access["token"],
            "GIT_AUTHOR_NAME": commit["author_name"],
            "GIT_AUTHOR_EMAIL": commit["author_email"],
            "GIT_COMMITTER_NAME": commit["author_name"],
            "GIT_COMMITTER_EMAIL": commit["author_email"],
        }
        if access["ca_certificate"]:  # of a site with a CA of its own; never turn the verification off instead
            ca = directory / "ca.pem"
            ca.write_text(access["ca_certificate"] + "\n", encoding="ascii")
            environment["GIT_SSL_CAINFO"] = str(ca)
        repository = cls(directory / "work", environment, "\n".join(commit["trailers"]))
        of_branch = ["--branch", branch] if branch else []
        repository._git("clone", "--depth", "1", *of_branch, access["url"], str(repository.path), cwd=directory)
        return repository

    def _git(self, *arguments: str, cwd: Path | None = None) -> None:
        """What git says goes to the log."""
        if self._code(*arguments, cwd=cwd):
            sys.exit(f"git {arguments[0]} failed, see above")

    def _code(self, *arguments: str, cwd: Path | None = None) -> int:
        return subprocess.run(["git", *arguments], cwd=cwd or self.path, env=self.environment, check=False).returncode

    def switch(self, branch: str) -> None:
        """To a branch of the plugin's own, which can be there from an earlier run."""
        if self._code("ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}") == 0:
            self._git("fetch", "--depth", "1", "origin", f"refs/heads/{branch}")
            self._git("switch", "--force-create", branch, "FETCH_HEAD")
        else:
            self._git("switch", "--force-create", branch)

    def commit(self, message: str) -> bool:
        """False if nothing changed."""
        self._git("add", "--all")
        if self._code("diff", "--cached", "--quiet") == 0:
            return False
        self._git("commit", "--quiet", "--message", message, "--message", self.trailers)
        return True

    def push(self) -> None:
        if self._code("push", "origin", "HEAD"):
            sys.exit("The push was refused, see above. Is the branch protected?")
