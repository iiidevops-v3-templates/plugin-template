"""The jobs. Each run is a new container that ends by itself."""

import json
import logging
import os
import sys
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request
from urllib.request import urlopen

from .devops import ApiError
from .devops import call
from .repository import Repository

logger = logging.getLogger(__name__)

# The providers with OpenAI's API, by their names in the platform. Their hosts are in `egress` of plugin.yaml.
CHAT_URLS = {
    "google": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}

OWN_BRANCH = "notebook/note"
FILE = "NOTEBOOK.md"


def token() -> str:
    return os.environ["DEVOPS_PLUGIN_TOKEN"]


def keep(filename: str, text: str) -> None:
    """Members of the project can download it from the page of the run."""
    call("PUT", f"/v3/plugins/job/outputs/{quote(filename)}", token(), text.encode())
    logger.info("Kept the file %s", filename)


# --- write_note --- #


def write_note(run: dict[str, Any]) -> None:
    project, inputs = run["project"], run["inputs"]
    text = f"# {inputs['title']}\n\n{inputs['text'] or ''}\n"
    ai = project_ai(project["id"], inputs["ai"])
    if inputs["ask_model"]:
        if ai is None:
            sys.exit("The project has no AI setting that is on")
        text += f"\n{ask(ai, text)}\n"

    repository = Repository.clone(inputs["branch"])
    if inputs["push_to"] == "own":
        repository.switch(OWN_BRANCH)
    file = repository.path / FILE
    file.unlink(missing_ok=True)  # in someone else's repository it can be a link to elsewhere
    file.write_text(text, encoding="utf-8")
    if repository.commit(f"docs: {inputs['title']}"):
        repository.push()
    else:
        logger.info("The branch has this note already, nothing to do")
    keep(FILE, text)


def project_ai(project_id: str, token_id: str | None) -> dict[str, Any] | None:
    """The AI setting that was chosen, else the project's default. The token in it must not get into the log: the
    platform does not mask it there."""
    query = f"?token_id={token_id}" if token_id else ""
    try:
        ai = call("GET", f"/v3/projects/{project_id}/ai{query}", token())
    except ApiError as error:
        if error.code != "project_ai_missing":
            raise
        logger.info("The project has no AI setting that is on")
        return None
    logger.info("The project's AI: %s, model %s, setting %s", ai["provider"], ai["model"], ai["name"])
    return ai


def ask(ai: dict[str, Any], text: str) -> str:
    if ai["provider"] not in CHAT_URLS:
        sys.exit(f"This plugin cannot use the AI provider {ai['provider']}, only {', '.join(CHAT_URLS)}")
    message = {"role": "user", "content": f"Summarize this note in one sentence, in its language:\n\n{text}"}
    body = json.dumps({"model": ai["model"], "messages": [message]}).encode()
    headers = {"Authorization": f"Bearer {ai['token']}", "Content-Type": "application/json"}
    try:
        with urlopen(Request(CHAT_URLS[ai["provider"]], body, headers), timeout=120) as response:
            answer = json.load(response)
    except HTTPError as error:  # not what it says: that can have a part of the token
        sys.exit(f"{ai['provider']} answered {error.code}")
    logger.info("The model answered")
    return answer["choices"][0]["message"]["content"]


# --- summary --- #


def summary(run: dict[str, Any]) -> None:
    """For each project by the schedule, and by events. Doing it twice does no harm."""
    project, event = run["project"], run["event"]
    lines = [f"Started by: {run['trigger']}, attempt {run['attempt']}"]
    if event:
        lines.append(f"Event: {event['type']} {event['id']} of {event['at']}")
    if project:  # none after project.deleted
        members = call("GET", f"/v3/plugins/projects/{project['id']}/members?all=true", token())
        lines.append(f"Project: {project['identifier']} {project['name']}")
        lines.append(f"Members: {', '.join(member['username'] for member in members)}")
    for line in lines:
        logger.info(line)
    keep("summary.txt", "\n".join(lines) + "\n")


JOBS = {"write_note": write_note, "summary": summary}


def main() -> None:
    run = call("GET", "/v3/plugins/job/input", token())
    logger.info("Run %s of %s, started by: %s", run["run_id"], run["job"], run["trigger"])
    try:
        JOBS[run["job"]](run)
    except ApiError as error:
        sys.exit(str(error))
    logger.info("Done")
