"""Bring labeled or auto-merge-armed pull requests up to date with main and rerun their required checks.

A PR is handled only when it is open, not a draft, from this repository, carries the label
(default: automerge) or has auto-merge enabled, and GitHub reports it as BEHIND the base branch. The ruleset requires a
branch to be current before it merges, so a PR that falls behind would otherwise wait forever.

After `gh pr update-branch`, the script waits until the PR's head commit changes, then dispatches
the required workflows on the PR's branch. GitHub answers update-branch with 202 Accepted, so the
branch can still be at its old head for a few seconds, and a run dispatched then would report on
the wrong commit. A branch updated with GITHUB_TOKEN starts no workflow runs by itself, and
workflow_dispatch is the exception GitHub documents. A head that does not move in time is a failure.

Usage, with gh authenticated:
  python scripts/keep_prs_current.py             update every PR that is behind
  python scripts/keep_prs_current.py --dry-run   list what would be updated
  python scripts/keep_prs_current.py --label x   use another label
Exit status is 1 when listing, updating, waiting or dispatching failed for any PR, and 2 for bad usage.
"""

import json
import subprocess
import sys
import time

LABEL = "automerge"
REQUIRED_WORKFLOWS = ("task-logs.yml", "regression.yml")
PAGE = 100
HEAD_ATTEMPTS = 12
HEAD_DELAY = 5


def run_gh(*args):
    result = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=False)
    return result.returncode, (result.stdout if result.returncode == 0 else result.stderr or result.stdout).strip()


def skip_reason(item):
    if item["isDraft"]:
        return "is a draft"
    if item["isCrossRepository"]:
        return "comes from a fork"
    state = item["mergeStateStatus"]
    if state == "DIRTY":
        return "has conflicts; resolve them by hand"
    if state != "BEHIND":
        return f"is not behind main ({state.lower()})"
    return ""


def wanted(item, label):
    names = [entry.get("name") for entry in item.get("labels") or [] if isinstance(entry, dict)]
    return label in names or bool(item.get("autoMergeRequest"))


def head_moved(gh, number, old, sleep):
    """Poll until the PR's head commit is no longer `old`. Returns the new head, or "" on timeout."""
    for attempt in range(HEAD_ATTEMPTS):
        code, text = gh("pr", "view", str(number), "--json", "headRefOid")
        if code == 0:
            try:
                head = json.loads(text)["headRefOid"]
            except (ValueError, KeyError, TypeError):
                head = old
            if head != old:
                return head
        if attempt + 1 < HEAD_ATTEMPTS:
            sleep(HEAD_DELAY)
    return ""


def main(argv, gh=None, sleep=time.sleep):
    gh = gh or run_gh
    args = argv[1:]
    dry_run = "--dry-run" in args
    label = LABEL
    if "--label" in args:
        position = args.index("--label") + 1
        if position >= len(args) or args[position].startswith("-"):
            print("--label needs a value")
            return 2
        label = args[position]

    code, text = gh("pr", "list", "--state", "open",
                    "--json", "number,isDraft,mergeStateStatus,headRefName,headRefOid,isCrossRepository,labels,autoMergeRequest",
                    "--limit", str(PAGE))
    if code != 0:
        print(f"Could not list pull requests: {text}")
        return 1
    try:
        prs = json.loads(text or "[]")
    except ValueError:
        print(f"Could not read the pull request list: unreadable output {text[:80]!r}")
        return 1
    if len(prs) >= PAGE:
        print(f"Only the first {PAGE} open PRs were listed; more may exist.")
    # A PR with the label and auto-merge on appears once in the listing, so it is handled once.
    prs = [item for item in prs if wanted(item, label)]
    if not prs:
        print(f"No open PR carries the {label} label or has auto-merge on.")
        return 0

    failed = False
    for item in prs:
        number, branch = item["number"], item["headRefName"]
        reason = skip_reason(item)
        if reason:
            print(f"skipped  #{number}: {reason}")
        elif dry_run:
            print(f"would update #{number} ({branch}) and dispatch {', '.join(REQUIRED_WORKFLOWS)}")
        else:
            code, text = gh("pr", "update-branch", str(number))
            if code != 0:
                print(f"failed   #{number}: update-branch: {text}")
                failed = True
                continue
            print(f"updated  #{number}")
            if not head_moved(gh, number, item["headRefOid"], sleep):
                print(f"failed   #{number}: the branch head did not move after update-branch")
                failed = True
                continue
            for workflow in REQUIRED_WORKFLOWS:
                code, text = gh("workflow", "run", workflow, "--ref", branch)
                if code != 0:
                    print(f"failed   #{number}: dispatch {workflow}: {text}")
                    failed = True
                else:
                    print(f"started  {workflow} on {branch}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
