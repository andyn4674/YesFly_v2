"""Refuse a pull request merge until its task log records review and QA for the head.

Run from the root of the PR checkout. The workflow runs the base branch's copy of this
script, so a PR cannot change the rule that judges it. Event data arrives in the
environment: GATE_EVENT, GATE_ACTOR, GATE_BRANCH (the PR head branch) and GATE_HEAD
(the PR head SHA), plus GATE_BASE (the PR base SHA). A PR whose whole diff is docs-only
(see pr_scope.py) needs no task log. A missing GATE_BASE or any uncertainty means the full
rules. Exit 0 passes or skips, exit 1 fails with the reasons printed.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

from check_task_logs import git_changed_between
import pr_scope
from task_queue import TaskLog, as_commit, markdown_lines

REVIEW_SECTIONS = ("review handoff", "reviewer handoff")
QA_SECTIONS = ("qa handoff", "component qa handoff")
# A verdict starts its line, or its list item, with at most three spaces of indent. Four or more
# spaces make an indented code block, which quotes a verdict and does not record one.
SHA = r"`([0-9a-f]{7,40})`"
LEAD = r"^ {0,3}(?:[-*+]\s+)?"
APPROVED = re.compile(LEAD + r"\*\*Approved\*\* for " + SHA)
CHANGES_REQUESTED = re.compile(LEAD + r"\*\*Changes requested\*\* (?:for|on) " + SHA)
PASSED = re.compile(LEAD + r"\*\*Passed\*\* for " + SHA)
FAILED = re.compile(LEAD + r"\*\*Failed\*\* (?:for|on) " + SHA)
DEPENDABOT = "dependabot[bot]"


def is_ancestor(ancestor, head):
    return subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, head], capture_output=True, check=False,
    ).returncode == 0


def standing_verdict(log, sections, positive, negative):
    """The latest positive verdict that no later negative verdict for the same SHA revokes.

    Returns the matched groups, or an empty tuple. Lines in fenced examples do not count.
    """
    root = log.path.parent.parent
    standing = []
    # Not log.section(), which strips the text and would drop the indent of a first line.
    text = next(("\n".join(log.sections[name]) for name in sections if name in log.sections), "")
    for line, fenced in markdown_lines(text):
        if fenced:
            continue
        if match := positive.match(line):
            standing.append(match.groups())
        elif match := negative.match(line):
            revoked = as_commit(root, match.group(1)) or match.group(1)
            standing = [item for item in standing if (as_commit(root, item[0]) or item[0]) != revoked]
    return standing[-1] if standing else ()


def problems_for(log, head):
    """Reasons the log does not permit a merge of head. Empty when it does."""
    problems = []
    if log.status != "Complete":
        problems.append(f"Status is {log.status}, not Complete.")
    root = log.path.parent.parent
    review = standing_verdict(log, REVIEW_SECTIONS, APPROVED, CHANGES_REQUESTED)
    qa = standing_verdict(log, QA_SECTIONS, PASSED, FAILED)
    if not review:
        problems.append("The review handoff has no standing line starting **Approved** for with a backticked SHA. A later **Changes requested** for the same SHA revokes it.")
    if not qa:
        problems.append("The QA handoff has no standing line starting **Passed** for with a backticked SHA. A later **Failed** for the same SHA revokes it.")
    if not (review and qa):
        return problems
    approved, passed = as_commit(root, review[0]), as_commit(root, qa[0])
    if not approved or not passed:
        problems.append("A verdict SHA does not exist in this repository.")
    elif approved != passed:
        problems.append(f"Review and QA verdicts are not for the same SHA ({review[0]} and {qa[0]}).")
    elif not is_ancestor(approved, head):
        problems.append(f"Approved SHA {review[0]} is not an ancestor of the PR head {head}.")
    else:
        changed = git_changed_between(approved, head)
        if changed is None:
            problems.append(f"Could not compare {review[0]} with the PR head.")
        else:
            outside = [path for path in changed if not path.startswith("tasks/")]
            if outside:
                problems.append(
                    f"Files outside tasks/ changed after the approved SHA {review[0]}: " + ", ".join(outside)
                    + ". A new implementation SHA needs new review and QA."
                )
    return problems


def main(env=None):
    env = os.environ if env is None else env
    event, actor = env.get("GATE_EVENT", ""), env.get("GATE_ACTOR", "")
    branch, head = env.get("GATE_BRANCH", ""), env.get("GATE_HEAD", "")
    if event != "pull_request":
        print(f"Merge gate skipped: the {event or 'unknown'} event is not a pull request.")
        return 0
    if actor == DEPENDABOT:
        print("Merge gate skipped: Dependabot PRs use their own auto-merge flow.")
        return 0
    if not branch or not head:
        print("Merge gate failed: GATE_BRANCH and GATE_HEAD are required for a pull request.")
        return 1
    scope, why = pr_scope.decide(env.get("GATE_BASE", ""), head)
    if scope == pr_scope.DOCS_ONLY:
        print(f"Merge gate passed: {why[0].lower()}{why[1:]} A docs-only PR needs no task log, review or QA.")
        return 0
    print(why)
    matches = [
        log for log in (TaskLog.read(path) for path in sorted(Path("tasks").glob("*.md")) if path.name != "README.md")
        if log.branch == branch
    ]
    if not matches:
        print(
            f"Merge gate failed: no task log under tasks/ has Branch `{branch}`. "
            "Add a small task file for this PR (see tasks/README.md), complete its review and QA, then push."
        )
        return 1
    if len(matches) > 1:
        names = ", ".join(log.path.name for log in matches)
        print(f"Merge gate failed: more than one task log names branch `{branch}`: {names}.")
        return 1
    log = matches[0]
    problems = problems_for(log, head)
    if problems:
        print(f"Merge gate failed for tasks/{log.path.name}:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print(f"Merge gate passed: tasks/{log.path.name} is Complete with review and QA for one SHA that the head extends only within tasks/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
