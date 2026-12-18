"""Derive the assignment queue and role briefs from the current task logs."""

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from check_task_logs import BACKTICKED, FIELD_LINE, SHA, parse_status
from start_task_worktree import worktrees


TASK_NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*\.md"
TASK_REF = re.compile(rf"(?:\]\(|\x60)(?:\./)?(?:tasks/)?({TASK_NAME})(?=\)|\x60|#)")
# A plain path counts only with its tasks/ prefix and not inside a longer path such as docs/tasks/x.md.
PLAIN_TASK_REF = re.compile(rf"(?<![\w./\\-])(?:\./)?tasks/({TASK_NAME})")
FENCE = re.compile(r"^\s*(?:\x60{3,}|~{3,})")
IMPLEMENTATION = re.compile(
    r"^\s*(?:-\s+)?(?:\*\*)?Implementation(?:\s+(?:SHA|commit))?(?:[:*\s]+)\x60([0-9a-f]{7,40})\x60",
    re.I,
)
VERDICT = re.compile(
    r"^\s*(?:-\s+)?\*\*(Approved|Changes requested|Passed|Failed|Blocked)\*\*"
    r"(?: (?:for|on)(?: the same)? \x60?([0-9a-f]{7,40})\b)?"
)
ROLE_FILES = {"coder", "researcher", "designer", "orchestrator", "reviewer", "qa"}


def git(root, *args):
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, encoding="utf-8", check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def as_commit(root, value):
    return git(root, "rev-parse", "--verify", "--end-of-options", f"{value}^{{commit}}") if value else ""


def markdown_lines(text):
    """Yield lines and whether they are part of a fenced example."""
    fence = None
    for line in text.splitlines():
        marker = FENCE.match(line)
        if marker:
            token = marker.group().lstrip()
            if fence is None:
                fence = token
            elif token.startswith(fence) and not line[marker.end():].strip():
                fence = None
            yield line, True
        else:
            yield line, fence is not None


@dataclass
class TaskLog:
    path: Path
    fields: dict[str, str]
    sections: dict[str, list[str]]

    @classmethod
    def read(cls, path):
        fields, sections = {}, {}
        heading = ""
        for line, in_fence in markdown_lines(path.read_text(encoding="utf-8")):
            if not in_fence and line.startswith("## "):
                heading = line[3:].strip().lower()
                continue
            if not heading and not in_fence and (field := FIELD_LINE.match(line)):
                fields.setdefault(field[1].strip(), field[2].strip())
            sections.setdefault(heading, []).append(line)
        return cls(path, fields, sections)

    @property
    def status(self):
        return parse_status(self.fields.get("Status", "")) or "?"

    @property
    def branch(self):
        values = BACKTICKED.findall(self.fields.get("Branch") or self.fields.get("Branch and worktree", ""))
        return values[0] if values else ""

    def section(self, *names):
        return next(("\n".join(self.sections[name]).strip() for name in names if name in self.sections), "")

    def latest(self, sections, pattern):
        matches = [
            match for line, fenced in markdown_lines(self.section(*sections))
            if not fenced and (match := pattern.match(line))
        ]
        return matches[-1].groups() if matches else ()


def load_logs(root, include_worktrees):
    def read_logs(directory):
        for path in sorted((directory / "tasks").glob("*.md")):
            if path.name != "README.md":
                yield TaskLog.read(path)

    tasks = {task.path.name: task for task in read_logs(root)}
    warnings, owners = [], {}
    if include_worktrees:
        for tree, branch, prunable in worktrees():
            if not branch:
                continue
            if prunable or not tree.is_dir():
                warnings.append(f"Worktree for {branch} is unavailable at {tree}.")
                continue
            for task in read_logs(tree):
                if task.branch != branch:
                    continue
                name = task.path.name
                if name in owners:
                    raise ValueError(f"{name} is claimed by {owners[name]} and {branch}")
                owners[name] = branch
                tasks[name] = task
    return tasks, warnings


def next_step(task, tasks):
    """Return a queue message, an optional handoff role, and its resolved commit."""
    status = task.status
    role, commit = "", ""
    if status == "Blocked":
        reason = task.fields.get("Blocker", "").strip() or "See task log"
        message = f"Blocked — {reason}"
    elif status in {"Ready", "Backlog"}:
        waiting = []
        text = task.fields.get("Dependencies", "")
        for name in dict.fromkeys(TASK_REF.findall(text) + PLAIN_TASK_REF.findall(text)):
            dependency = tasks.get(name)
            if dependency is None or dependency.status != "Complete":
                waiting.append(f"\x60tasks/{name}\x60 ({dependency.status if dependency else 'missing'})")
        if waiting:
            message = "Waiting for " + ", ".join(waiting)
        elif status == "Ready":
            message, role = "Start", "assignment"
        else:
            message = "Plan when ready"
    elif status in {"Ready for review", "Ready for QA"}:
        recorded = task.latest(("implementation handoff", "coder handoff"), IMPLEMENTATION)
        root = task.path.parent.parent
        implementation = as_commit(root, recorded[0]) if recorded else ""
        if not implementation:
            message = "Implementation SHA is missing or unavailable"
        elif status == "Ready for review":
            message, role, commit = f"Review \x60{implementation}\x60", "reviewer", implementation
        else:
            review = task.latest(("review handoff", "reviewer handoff"), VERDICT)
            qa = task.latest(("qa handoff", "component qa handoff"), VERDICT)
            if not review or review[0] != "Approved":
                message = "Approval is missing"
            elif as_commit(root, review[1]) != implementation:
                message = "Approval does not match the implementation SHA"
            elif qa and as_commit(root, qa[1]) == implementation and qa[0] in {"Passed", "Failed", "Blocked"}:
                if qa[0] == "Passed":
                    message, role, commit = f"Integrate \x60{implementation}\x60", "orchestrator", implementation
                else:
                    message = f"Resolve QA result ({qa[0]}) for \x60{implementation}\x60"
            else:
                message, role, commit = f"QA \x60{implementation}\x60", "qa", implementation
    elif status == "In progress":
        message, role = "In progress", "assignment"
    else:
        message = "Check task status"
    return message, role, commit


def render_queue(tasks):
    lines = [
        "## Task queue", "",
        "| Task | Owner | Status | Next step |",
        "| --- | --- | --- | --- |",
    ]
    for name, task in sorted(tasks.items()):
        if task.status == "Complete":
            continue
        message, _, _ = next_step(task, tasks)
        owner = task.fields.get("Owner") or task.fields.get("Role") or "—"
        cells = [f"\x60tasks/{name}\x60", owner, task.status, message]
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
    if len(lines) == 4:
        return "## Task queue\n\nNo open tasks."
    return "\n".join(lines)


def render_brief(task, tasks):
    message, role, commit = next_step(task, tasks)
    if not role:
        raise ValueError(message)
    fields = task.fields
    declared_role = fields.get("Role") or fields.get("Owner") or ""
    if role == "assignment":
        role = declared_role.split()[0].lower() if declared_role else ""
        if role not in ROLE_FILES:
            raise ValueError("Set the task's Role to identify its assignment instructions")

    root = task.path.parent.parent
    task_name = f"tasks/{task.path.name}"
    lines = [
        f"# {role.title()} brief for {task_name}", "",
        f"Read \x60AGENTS.md\x60, \x60agents/{role}.md\x60, and \x60{task_name}\x60.",
    ]
    for field in ("Owner", "Spec", "Dependencies", "Compose project and port"):
        if fields.get(field):
            lines.append(f"- **{field}:** {fields[field]}")
    if task.branch:
        combined = BACKTICKED.findall(fields.get("Branch and worktree", ""))
        declared_path = BACKTICKED.findall(fields.get("Worktree", "")) or combined[1:]
        registered = next((tree for tree, branch, stale in worktrees() if branch == task.branch and not stale), None)
        assigned_path = str(registered.resolve()) if registered else (
            declared_path[0] if declared_path else "Unrecorded"
        )
        baseline = SHA.search(fields.get("Baseline commit", ""))
        baseline = as_commit(root, baseline[0]) if baseline else ""
        start = git(root, "log", "-n", "1", "--diff-filter=A", "--format=%H", "--", task_name)
        lines += [
            f"- **Branch:** \x60{task.branch}\x60",
            f"- **Worktree:** \x60{assigned_path}\x60",
            f"- **Baseline SHA:** {baseline or 'Unresolved'}",
            f"- **Assignment SHA:** {start or 'Unresolved'}",
        ]
    if commit:
        lines.append(f"- **Implementation SHA to verify:** \x60{commit}\x60")
    if fields.get("Owned paths"):
        lines.append(f"- **Implementation scope:** {fields['Owned paths']}")
    if role in {"reviewer", "qa"}:
        lines.append("Check the stated SHA and report findings to the orchestrator. Record the verdict in your handoff section.")
    else:
        lines.append("Route shared changes, blockers, and decisions through the orchestrator.")
    for heading, aliases in [
        ("Objective", ("objective",)),
        ("Acceptance criteria", ("acceptance criteria",)),
        ("Verification and handoff", ("verification and handoff", "verification handoff", "verification")),
    ]:
        content = task.section(*aliases)
        if content:
            lines.extend(["", f"## {heading}", "", content])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worktrees", action="store_true", help="include logs owned by other registered branches")
    parser.add_argument("--brief", metavar="TASK", help="print the next agent's brief for a task")
    args = parser.parse_args()
    try:
        root = Path.cwd()
        if not (root / "tasks").is_dir():
            raise ValueError("Run from the root of a YesFly checkout")
        tasks, warnings = load_logs(root, args.worktrees)
        for warning in warnings:
            print(warning, file=sys.stderr)
        if args.brief:
            name = args.brief.replace("\\", "/").removeprefix("./").removeprefix("tasks/")
            if not name.endswith(".md"):
                name += ".md"
            if name not in tasks:
                raise ValueError(f"Unknown task {args.brief}")
            print(render_brief(tasks[name], tasks))
        else:
            print(render_queue(tasks))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
