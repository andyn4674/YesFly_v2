"""Bring labeled pull requests up to date with main and rerun their required checks.

A PR is handled only when it is open, not a draft, from this repository, carries the label
(default: automerge), and GitHub reports it as BEHIND the base branch. The ruleset requires a
branch to be current before it merges, so a PR that falls behind would otherwise wait forever.

After `gh pr update-branch`, the script dispatches the required workflows on the PR's branch.
A branch updated with GITHUB_TOKEN starts no workflow runs by itself, and workflow_dispatch is
the exception GitHub documents. The dispatched runs report on the new head commit.

Usage, with gh authenticated:
  python scripts/keep_prs_current.py             update every PR that is behind
  python scripts/keep_prs_current.py --dry-run   list what would be updated
  python scripts/keep_prs_current.py --label x   use another label
Exit status is 1 when listing, updating or dispatching failed for any PR.
"""

import json
import subprocess
import sys

LABEL = "automerge"
REQUIRED_WORKFLOWS = ("task-logs.yml", "regression.yml")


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


def main(argv, gh=None):
    gh = gh or run_gh
    args = argv[1:]
    dry_run = "--dry-run" in args
    label = args[args.index("--label") + 1] if "--label" in args else LABEL

    code, text = gh("pr", "list", "--state", "open", "--label", label,
                    "--json", "number,isDraft,mergeStateStatus,headRefName,isCrossRepository",
                    "--limit", "100")
    if code != 0:
        print(f"Could not list pull requests: {text}")
        return 1
    prs = json.loads(text or "[]")
    if not prs:
        print(f"No open PR carries the {label} label.")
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
