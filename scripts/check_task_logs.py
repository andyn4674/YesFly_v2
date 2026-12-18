"""Check task logs under tasks/ against the evidence rules in tasks/README.md.

Checks form, not truth: it confirms a ticked box cites evidence, that cited SHAs
exist, that cited tests (`path::Class::test`) are defined with def or class in that
file at the cited commit, and that each cited test also names a before state
(`<sha>~N`) where it failed. That state must differ from the
cited commit in something other than task logs. Reviewers and QA judge whether the evidence proves the criterion.

Usage:
  python scripts/check_task_logs.py [tasks_dir]            check the logs
  python scripts/check_task_logs.py --index [tasks_dir]    print the task index
  python scripts/check_task_logs.py --check-ports [tasks_dir]
                                                           also report open tasks' ports already in use

The index is generated from the task logs on demand and is not stored, so it
cannot drift from them or conflict between branches.
"""

import re
import socket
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
SHA_REF = re.compile(r"\b((?=[0-9a-f]*\d)[0-9a-f]{7,40})(~\d+)?")
TEST_REF = re.compile(r"`([^`]*::[^`]*)`")
VERDICT = re.compile(r"\*\*(Approved|Passed)\*\* (?:for|on)(?: the same)? `?([0-9a-f]{7,40})")  # "for" is the documented form
COMPOSE_LINE = re.compile(r"^- \*\*Compose project and port:\*\*\s*`([^`<>]+)`,\s*`(\d+)`")
RESERVED_PORTS = {"8080"}  # compose.yaml default, also used by the regression workflow
FIELD_LINE = re.compile(r"^- \*\*([^*:]+):\*\*\s*(.*)$")
BACKTICKED = re.compile(r"`([^`]+)`")
INDEX_HEADER = ["Task", "Role", "Status", "Branch", "Verified SHA"]


def parse_status(value):
    """Return the known status that the status line starts with, else None."""
    for status in STATUSES:  # longest multi-word names come first
        if value.startswith(status):
            return status
    return None


def same_commit(a, b):
    return a.startswith(b) or b.startswith(a)


def evidence_sha(evidence):
    """The commit a piece of evidence is read at: its last SHA without a ~N suffix, else HEAD."""
    plain = [m.group(1) for m in SHA_REF.finditer(evidence) if not m.group(2)]
    return plain[-1] if plain else "HEAD"


def check_cited_tests(where, evidence, read_at, changed=None):
    """Each `path::Class::test` in the evidence must exist in that file at the cited commit.

    With `changed`, the before state must also differ from the cited commit in something other than task logs.
    """
    errors = []
    sha = evidence_sha(evidence)
    refs = TEST_REF.findall(evidence)
    if refs and not any(m.group(2) for m in SHA_REF.finditer(evidence)):
        errors.append(f"{where}: evidence cites a test but no before state; add where it fails, such as `<sha>~1`")
    before = [m.group(1) + m.group(2) for m in SHA_REF.finditer(evidence) if m.group(2)]
    if refs and before and changed is not None:
        files = changed(before[0], sha)
        if files is None:
            errors.append(f"{where}: cannot compare {before[0]} with {sha}")
        elif not [f for f in files if not f.startswith("tasks/")]:
            errors.append(f"{where}: no change outside tasks/ between {before[0]} and {sha}, so the test cannot have failed there")
    for ref in refs:
        path, *names = ref.split("::")
        source = read_at(sha, path)
        if source is None:
            errors.append(f"{where}: evidence cites {path}, which does not exist at {sha}")
            continue
        for name in names:
            bare = name.split("[")[0].strip()
            defined = rf"^\s*(?:async\s+)?(?:def|class)\s+{re.escape(bare)}\b"
            if bare and not re.search(defined, source, re.M):
                errors.append(f"{where}: evidence cites {bare}, which is not found in {path} at {sha}")
    return errors


def check_task(name, text, sha_exists, read_at=None, changed=None):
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
                if read_at is not None:
                    errors += check_cited_tests(where, evidence, read_at, changed)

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


def parse_compose(text):
    """Return (project, port) from a task's Compose line, or None."""
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            match = COMPOSE_LINE.match(line)
            if match:
                return match.group(1), match.group(2)
    return None


def check_compose(found):
    """found maps a task file name to (status, project, port).

    Complete tasks have released their resources, so only open tasks are compared.
    """
    errors = []
    open_tasks = {n: v for n, v in found.items() if v[0] != "Complete"}
    for label, index in (("Compose project", 1), ("host port", 2)):
        owners = {}
        for name, value in sorted(open_tasks.items()):
            owners.setdefault(value[index], []).append(name)
        for value, names in owners.items():
            if len(names) > 1:
                errors.append(f"{label} '{value}' is used by open tasks {', '.join(names)}")
    for name, (_, _, port) in sorted(open_tasks.items()):
        if port in RESERVED_PORTS:
            errors.append(f"{name}: host port {port} is reserved for the default stack")
    return errors


def port_is_free(port):
    """True if nothing is listening on the port on this machine."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", int(port))) != 0


def check_ports(found, is_free):
    """Report host ports of open tasks that something is already using. Opt-in: a task's own running stack uses its port."""
    return [
        f"{name}: host port {port} is already in use on this machine"
        for name, (status, _, port) in sorted(found.items())
        if status != "Complete" and not is_free(port)
    ]


def index_row(name, text):
    """One Markdown table row for a task log, read from its header fields."""
    title = name
    fields = {}
    passed = []
    in_fence = False
    in_header = True  # header fields sit above the first '## ' heading
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            in_header = False
        if title == name and line.startswith("# "):
            title = line[2:].strip().removeprefix("Task:").strip()
        field = FIELD_LINE.match(line)
        if field and in_header:
            fields.setdefault(field.group(1).strip(), field.group(2).strip())
        passed += [sha for kind, sha in VERDICT.findall(line) if kind == "Passed"]

    status = parse_status(fields.get("Status", "")) or "?"
    role = fields.get("Role") or fields.get("Owner") or "n/a"
    branch_value = fields.get("Branch") or fields.get("Branch and worktree") or ""
    branch = BACKTICKED.search(branch_value)
    verified = f"`{passed[-1][:7]}`" if passed else "n/a"
    cells = [
        f"[{title}]({name})",
        role,
        status,
        f"`{branch.group(1)}`" if branch else "n/a",
        verified,
    ]
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def render_index(tasks):
    """tasks is a list of (file name, text). Returns the Markdown table."""
    lines = [
        "| " + " | ".join(INDEX_HEADER) + " |",
        "| " + " | ".join("---" for _ in INDEX_HEADER) + " |",
    ]
    lines += [index_row(name, text) for name, text in sorted(tasks)]
    return "\n".join(lines)


def git_sha_exists(sha):
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True, check=False
    )
    return result.returncode == 0


def git_changed_between(before, after):
    """Paths that differ between two commits, or None if either cannot be resolved."""
    result = subprocess.run(["git", "diff", "--name-only", before, after], capture_output=True, check=False)
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace").split()


def git_read_at(sha, path):
    """File contents at a commit, or None if the commit or file is missing."""
    result = subprocess.run(["git", "show", f"{sha}:{path}"], capture_output=True, check=False)
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace")


def main(argv):
    args = argv[1:]
    paths = [a for a in args if not a.startswith("--")]
    tasks_dir = Path(paths[0]) if paths else Path("tasks")
    task_files = [p for p in sorted(tasks_dir.glob("*.md")) if p.name != "README.md"]

    if "--index" in args:
        print(render_index([(p.name, p.read_text(encoding="utf-8")) for p in task_files]))
        return 0

    errors, statuses, compose = [], {}, {}
    for path in task_files:
        text = path.read_text(encoding="utf-8")
        errors += check_task(f"{tasks_dir.as_posix()}/{path.name}", text, git_sha_exists, git_read_at, git_changed_between)
        for line in text.splitlines():
            match = STATUS_LINE.match(line)
            if match:
                statuses[path.name] = parse_status(match.group(1).strip()) or ""
                break
        resources = parse_compose(text)
        if resources and path.name in statuses:
            compose[path.name] = (statuses[path.name], *resources)
    errors += check_compose(compose)
    if "--check-ports" in args:
        errors += check_ports(compose, port_is_free)

    for error in errors:
        print(error)
    print(f"{len(errors)} problem(s) in {len(statuses)} task log(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    # Task titles contain non-ASCII dashes. Avoid a console code page garbling them.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
