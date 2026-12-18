"""Check task logs under tasks/ against the evidence rules in tasks/README.md.

Checks form, not truth: it confirms a ticked box cites evidence and that cited
SHAs exist. Reviewers and QA judge whether the evidence proves the criterion.

Usage: python scripts/check_task_logs.py [tasks_dir]
"""

import re
import subprocess
import sys
from pathlib import Path

STATUSES = [
    "Ready for review",
    "Ready for QA",
    "In progress",
    "Backlog",
    "Ready",
    "Blocked",
    "Complete",
]
GATED = {"Ready for review", "Ready for QA", "Complete"}

STATUS_LINE = re.compile(r"^- \*\*Status:\*\*\s*(.+)$")
BRANCH_LINE = re.compile(r"^- \*\*Branch")
BOX = re.compile(r"^\s*- \[( |x|X)\]")
SHA = re.compile(r"\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b")
VERDICT = re.compile(r"\*\*(Approved|Passed)\*\* for `?([0-9a-f]{7,40})")
INDEX_ROW = re.compile(r"^\|\s*\[[^\]]+\]\(([^)]+\.md)\)\s*\|[^|]*\|\s*([^|]+?)\s*\|")


def parse_status(value):
    """Return the known status that the status line starts with, else None."""
    for status in STATUSES:  # longest multi-word names come first
        if value.startswith(status):
            return status
    return None


def same_commit(a, b):
    return a.startswith(b) or b.startswith(a)


def check_task(name, text, sha_exists):
    errors = []
    status = None
    is_coding = False
    boxes = 0
    unticked = 0
    approved, passed = [], []
    in_fence = False

    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        where = f"{name}:{number}"
        match = STATUS_LINE.match(line)
        if match and status is None:
            status = parse_status(match.group(1).strip())
            if status is None:
                errors.append(f"{where}: unrecognised Status '{match.group(1).strip()}'")
                status = ""
        if BRANCH_LINE.match(line):
            is_coding = True

        box = BOX.match(line)
        if box:
            boxes += 1
            if box.group(1) == " ":
                unticked += 1
            else:
                _, _, evidence = line.partition("Evidence:")
                cited = SHA.findall(evidence)
                if not evidence.strip() or not (cited or "`" in evidence):
                    errors.append(f"{where}: ticked box needs 'Evidence:' with a test, command, or SHA")
                for sha in cited:
                    if not sha_exists(sha):
                        errors.append(f"{where}: evidence cites {sha}, which is not a known commit")

        for kind, sha in VERDICT.findall(line):
            (approved if kind == "Approved" else passed).append(sha)
            if not sha_exists(sha):
                errors.append(f"{where}: {kind} verdict cites {sha}, which is not a known commit")

    if status is None:
        errors.append(f"{name}: missing '- **Status:**' line")
        return errors

    if status in GATED and unticked:
        errors.append(f"{name}: Status is '{status}' but {unticked} unticked box(es) remain")

    if boxes and is_coding:
        if status == "Ready for QA" and not approved:
            errors.append(f"{name}: Status is 'Ready for QA' but there is no Approved verdict")
        if status == "Complete" and not any(same_commit(a, p) for a in approved for p in passed):
            errors.append(f"{name}: Complete needs an Approved and a Passed verdict for the same SHA")

    return errors


def check_index(index_text, statuses):
    """statuses maps a task file name to its Status. Returns error strings."""
    errors = []
    rows = {}
    for line in index_text.splitlines():
        match = INDEX_ROW.match(line)
        if match:
            rows[match.group(1)] = match.group(2)

    for name, status in statuses.items():
        if name not in rows:
            errors.append(f"tasks/README.md: {name} is missing from the index")
        elif rows[name] != status:
            errors.append(f"tasks/README.md: {name} is '{rows[name]}' in the index but '{status}' in its log")
    for name in rows:
        if name not in statuses:
            errors.append(f"tasks/README.md: index lists {name}, which does not exist")
    return errors


def git_sha_exists(sha):
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True, check=False
    )
    return result.returncode == 0


def main(argv):
    tasks_dir = Path(argv[1]) if len(argv) > 1 else Path("tasks")
    errors, statuses = [], {}
    for path in sorted(tasks_dir.glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        errors += check_task(f"{tasks_dir.as_posix()}/{path.name}", text, git_sha_exists)
        for line in text.splitlines():
            match = STATUS_LINE.match(line)
            if match:
                statuses[path.name] = parse_status(match.group(1).strip()) or ""
                break

    index = tasks_dir / "README.md"
    if index.exists():
        errors += check_index(index.read_text(encoding="utf-8"), statuses)
    else:
        errors.append(f"{index.as_posix()}: missing")

    for error in errors:
        print(error)
    print(f"{len(errors)} problem(s) in {len(statuses)} task log(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
