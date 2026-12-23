"""Merges one pull request of a build task after "/zdruzi #PR commit" (ivek-zdruzi.yml). Everything is checked here again:
whoever wrote the comment, only a green and reviewed PR of this task can get into main. The same file is in all of Tim's repos
(the template is mursakt/predloga); what differs is in ivek-zdruzi.yml: REQUIRED (names of the jobs that must be green) and
AFTER (the workflow that tests main after the merge; empty = none).

    ISSUE=12 COMMENT="/zdruzi #34 <sha>" REPO=mursakt/ivek REQUIRED="pytest pregled" AFTER=tests.yml python3 .github/zdruzi.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

FINE = ("success", "skipped", "neutral")
REFUSED = "❌ Nisem združil"
CLOSES = r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#{}\b"
Api = Callable[..., Any]


class Refused(Exception):
    """Why not (Tim reads it)."""


def gh_api(path: str, method: str = "GET", **fields: Any) -> Any:
    command = ["gh", "api", "-X", method, path, *(f"-f{key}={value}" for key, value in fields.items())]
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[:300])
    return json.loads(done.stdout) if done.stdout.strip() else None


def order(comment: str) -> tuple[int, str]:
    first = (comment.strip().splitlines() or [""])[0].strip()  # some clients add a signature below
    found = re.fullmatch(r"/zdruzi #(\d+) ([0-9a-f]{40})", first)
    if not found:
        raise Refused("ukaz ni v pravi obliki")
    return int(found[1]), found[2]


def check_pr(pr: dict[str, Any], issue: int, sha: str, repo: str) -> None:
    if pr["state"] != "open" or pr.get("draft"):
        raise Refused("PR ni odprt")
    if pr["base"]["ref"] != "main" or (pr["head"].get("repo") or {}).get("full_name") != repo:
        raise Refused("PR ni iz tega repoja v main")
    if not re.search(CLOSES.format(issue), pr.get("body") or ""):
        raise Refused(f"PR ne pripada nalogi #{issue}")
    if pr["head"]["sha"] != sha:
        raise Refused("v PR je medtem prišla sprememba, ki še ni bila potrjena")


def check_runs(runs: list[dict[str, Any]], required: list[str]) -> None:
    if not required:
        raise Refused("v ivek-zdruzi.yml ni seznama preverjanj (REQUIRED)")
    newest: dict[str, dict[str, Any]] = {}
    for run in sorted(runs, key=lambda r: r["id"]):
        newest[run["name"]] = run
    missing = [name for name in required if (newest.get(name) or {}).get("conclusion") != "success"]
    others = [name for name, run in newest.items() if name not in missing and (run["status"] != "completed" or run["conclusion"] not in FINE)]
    if missing or others:
        raise Refused(f"ni vse zeleno: {', '.join(missing + others)}")


def merge(api: Api, repo: str, issue: int, comment: str, required: list[str], after: str = "",
          wait: Callable[[float], None] = time.sleep) -> str:
    number, sha = order(comment)
    if "ivek-naloga" not in [label["name"] for label in api(f"repos/{repo}/issues/{issue}")["labels"]]:
        raise Refused(f"#{issue} ni naloga za gradnjo")
    for pause in (0, 5, 10, 20):  # GitHub works out "mergeable" only when asked
        wait(pause)
        pr = api(f"repos/{repo}/pulls/{number}")
        check_pr(pr, issue, sha, repo)
        if pr.get("mergeable") is not None:
            break
    if not pr.get("mergeable"):
        raise Refused("konflikt z novejšo kodo v main")
    check_runs(api(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"], required)
    api(f"repos/{repo}/pulls/{number}/merge", "PUT", merge_method="squash", sha=sha)
    if after:  # what this token pushes starts no workflow by itself
        api(f"repos/{repo}/actions/workflows/{after}/dispatches", "POST", ref="main")
    try:
        api(f"repos/{repo}/git/refs/heads/{quote(pr['head']['ref'])}", "DELETE")
    except RuntimeError:  # GitHub may have deleted the branch already
        pass
    return f"PR #{number} je združen."


def main() -> int:
    repo, issue = os.environ["REPO"], int(os.environ["ISSUE"])
    try:
        print(merge(gh_api, repo, issue, os.environ["COMMENT"], os.environ.get("REQUIRED", "").split(), os.environ.get("AFTER", "")))
        return 0
    except Refused as exc:
        why = str(exc)
    except RuntimeError as exc:
        why = f"GitHub je vrnil napako ({exc})"
    print(why)
    gh_api(f"repos/{repo}/issues/{issue}/comments", "POST", body=f"{REFUSED}: {why}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
