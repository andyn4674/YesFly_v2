"""Claim a coding task's files and Compose resources before creating its worktree."""

import argparse
import os
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from check_task_logs import BACKTICKED, FIELD_LINE, RESERVED_PORTS, parse_compose, parse_status, port_is_free


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, encoding="utf-8").stdout


def relative_path(value):
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
        raise ValueError(f"Expected a repository-relative path: {value!r}")
    return path


@dataclass(frozen=True)
class Task:
    branch: str
    status: str | None
    worktree: str
    owned: list[str]
    compose: tuple[str, str] | None

    @classmethod
    def read(cls, text):
        fields = {}
        for line in text.splitlines():
            if line.startswith("## "):
                break
            match = FIELD_LINE.match(line)
            if match:
                fields.setdefault(*match.groups())
        branch_and_worktree = BACKTICKED.findall(fields.get("Branch and worktree", ""))
        branch = BACKTICKED.findall(fields.get("Branch", "")) or branch_and_worktree
        worktree = BACKTICKED.findall(fields.get("Worktree", "")) or branch_and_worktree[1:]
        compose = parse_compose(text)
        if "Compose project and port" in fields and not compose:
            raise ValueError("Write the Compose project and numeric port in separate backticks")
        if compose:
            project, port = compose
            compose = project, str(int(port))
        return cls(
            branch[0] if branch else "",
            parse_status(fields.get("Status", "")),
            worktree[0] if worktree else "",
            BACKTICKED.findall(fields.get("Owned paths", "")),
            compose,
        )


@contextmanager
def assignment_lock(common_dir):
    # Separate local worktrees share the Git common directory. The OS releases
    # the lock on process exit, even if Git fails to create the worktree.
    with (common_dir / "yesfly-task-assignment.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another task is being assigned. Retry after its worktree is created.") from error
        yield


def worktrees():
    for record in git("worktree", "list", "--porcelain", "-z").split("\0\0"):
        fields = {line.partition(" ")[0]: line.partition(" ")[2] for line in record.split("\0") if line}
        if "worktree" in fields:
            branch = fields.get("branch", "").removeprefix("refs/heads/")
            yield Path(fields["worktree"]), branch, "prunable" in fields


def registered_tasks(trees):
    for worktree, branch, prunable in trees:
        if not branch:
            continue
        if prunable or not worktree.is_dir():
            raise ValueError(f"Registered worktree for {branch} is unavailable at {worktree}. Restore it or close it out first.")
        for path in (worktree / "tasks").glob("*.md"):
            if path.name == "README.md":
                continue
            task = Task.read(path.read_text(encoding="utf-8"))
            # A task can be Complete while its PR is still waiting to merge.
            if task.branch == branch:
                yield task


def check_claim(candidate, active):
    errors = []
    wanted = [(value, relative_path(value.casefold())) for value in candidate.owned]
    for task in active:
        for value, target in wanted:
            for claim in task.owned:
                existing = relative_path(claim.casefold())
                if target == existing or target in existing.parents or existing in target.parents:
                    errors.append(f"{value} overlaps {claim} claimed by {task.branch}")
        if candidate.compose and task.compose:
            for label, wanted_value, existing_value in zip(("Compose project", "Host port"), candidate.compose, task.compose):
                if wanted_value == existing_value:
                    errors.append(f"{label} {wanted_value} is claimed by {task.branch}")
    if candidate.compose:
        _, port = candidate.compose
        if port in RESERVED_PORTS or not 1 <= int(port) <= 65535:
            errors.append(f"Host port {port} is reserved or invalid")
        elif not port_is_free(port):
            errors.append(f"Host port {port} is already in use")
    if errors:
        raise ValueError("\n".join(dict.fromkeys(errors)))


def start_task(task_file, revision):
    task_path = relative_path(task_file)
    if task_path.parent != PurePosixPath("tasks") or task_path.suffix != ".md" or task_path.name == "README.md":
        raise ValueError("Choose a task log under tasks/")
    start = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").strip()
    candidate = Task.read(git("show", f"{start}:{task_path}"))
    if candidate.status != "Ready" or not candidate.branch or not candidate.owned or not candidate.worktree:
        raise ValueError("The committed task must be Ready and name its branch, worktree, and owned paths")
    if git("check-ref-format", "--branch", candidate.branch).strip() != candidate.branch:
        raise ValueError("The task must specify a literal Git branch name")
    relative_target = relative_path(candidate.worktree)
    if relative_target.parts[0] != ".worktrees" or len(relative_target.parts) < 2:
        raise ValueError("The task worktree must be under .worktrees/")
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip())
    with assignment_lock(common):
        trees = list(worktrees())
        root = trees[0][0].resolve()
        target = (root / relative_target).resolve()
        worktree_dir = (root / ".worktrees").resolve()
        if not worktree_dir.is_relative_to(root) or not target.is_relative_to(worktree_dir) or target == worktree_dir:
            raise ValueError("The resolved worktree path must stay under the repository's .worktrees directory")
        check_claim(candidate, registered_tasks(trees))
        git("worktree", "add", "-b", candidate.branch, str(target), start)
    print(f"{candidate.branch} at {start} in {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", help="committed task log path, such as tasks/add-map.md")
    parser.add_argument("start", help="commit that adds the assignment")
    args = parser.parse_args()
    try:
        start_task(args.task, args.start)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
