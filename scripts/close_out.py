"""Remove finished task branches and their worktrees.

A local branch is removed only when all of these hold:
  - it is reachable from the base branch (default: main),
  - its worktree, if it has one, has no uncommitted changes,
  - if a task log under tasks/ names it in its Branch field, that log has Status Complete.
A merged, clean branch that no task log names, such as a chore or docs branch, is removed too.
Anything else is kept and the reason is printed. The branch you are on is never touched, and the
base branch is never listed.

On Windows a worktree cannot be deleted while any program, such as a shell or an editor, has that
folder open. The script then keeps the branch, says so, and exits 1. Close the program and rerun
with --apply. It also removes an empty folder left behind under .worktrees/ that no worktree uses.

Usage, from the base branch's checkout:
  python scripts/close_out.py             dry run: list what would be removed
  python scripts/close_out.py --apply     remove the worktrees and local branches
  python scripts/close_out.py --base dev  use a different base branch

For a removed branch whose log has a Compose project, the script also runs
`docker compose -p <project> down` when Docker is installed. Remote branches are
deleted by GitHub's "delete branch on merge" setting, not by this script.
"""

import subprocess
import sys
from pathlib import Path

from check_task_logs import BACKTICKED, FIELD_LINE, parse_compose, parse_status


def decide(entry):
    """Reasons to keep a branch. An empty list means it can be removed."""
    reasons = []
    if not entry["merged"]:
        reasons.append("not merged into the base branch")
    if entry["path"] and not entry["clean"]:
        reasons.append("worktree has uncommitted changes")
    if entry["status"] not in (None, "Complete"):
        reasons.append(f"task is {entry['status']}")
    if not reasons and entry.get("current"):
        reasons.append("it is checked out here; switch to the base branch and rerun")
    return reasons


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def task_logs(tasks_dir):
    """Map branch name to (status, compose project) from each task log's header fields."""
    found = {}
    for path in sorted(Path(tasks_dir).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        fields, in_fence = {}, False
        for line in text.splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            elif line.startswith("## "):
                break
            elif not in_fence:
                match = FIELD_LINE.match(line)
                if match:
                    fields.setdefault(match.group(1).strip(), match.group(2).strip())
        value = fields.get("Branch") or fields.get("Branch and worktree") or ""
        branch = BACKTICKED.search(value)
        if branch:
            compose = parse_compose(text)
            found[branch.group(1)] = (parse_status(fields.get("Status", "")) or "?", compose[0] if compose else None)
    return found


def worktrees():
    """Map branch name to worktree path for every worktree, the first being the main checkout."""
    out = git("worktree", "list", "--porcelain").stdout
    mapping, path = {}, None
    for line in out.splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line.startswith("branch refs/heads/"):
            mapping[line[len("branch refs/heads/"):]] = path
    return mapping


def gather(base, tasks_dir):
    trees = worktrees()
    main_path = next(iter(trees.values()), None)
    current = git("branch", "--show-current").stdout.strip()
    logs = task_logs(tasks_dir)
    entries = []
    for branch in git("for-each-ref", "refs/heads", "--format=%(refname:short)").stdout.split():
        if branch == base:
            continue
        path = trees.get(branch)
        if path == main_path:
            path = None
        status, project = logs.get(branch, (None, None))
        entries.append({
            "branch": branch,
            "path": path,
            "current": branch == current,
            "merged": git("merge-base", "--is-ancestor", branch, base).returncode == 0,
            "clean": path is None or not git("-C", path, "status", "--porcelain").stdout.strip(),
            "status": status,
            "project": project,
        })
    return entries


LOCKED = ("permission denied", "being used by another process", "resource busy")


def removal_hint(stderr, path):
    """Explain a failed worktree removal that looks like a folder another program has open."""
    if any(marker in stderr.lower() for marker in LOCKED):
        return (f"another program may have {path} open. Close it (a shell or editor in that folder"
                " is the usual cause), then rerun: python scripts/close_out.py --apply")
    return ""


def empty_leftovers(root, registered):
    """Empty folders under .worktrees/ that no worktree uses, such as one a failed removal left."""
    base = Path(root) / ".worktrees"
    if not base.is_dir():
        return []
    # The main checkout is registered too, and it contains .worktrees, so it does not count as one
    # of the worktrees to protect.
    here = base.resolve()
    taken = {tree for tree in (Path(path).resolve() for path in registered)
             if tree != here and tree not in here.parents}

    def inside_a_worktree(folder):
        resolved = folder.resolve()
        return any(resolved == tree or tree in resolved.parents for tree in taken)

    return sorted(
        folder for folder in base.rglob("*")
        if folder.is_dir() and not inside_a_worktree(folder) and not any(folder.iterdir())
    )


def compose_down(project):
    try:
        subprocess.run(["docker", "compose", "-p", project, "down"], capture_output=True, check=False)
    except FileNotFoundError:
        pass


def main(argv):
    args = argv[1:]
    apply = "--apply" in args
    base = args[args.index("--base") + 1] if "--base" in args else "main"
    exit_code = 0
    for item in gather(base, "tasks"):
        reasons = decide(item)
        if reasons:
            print(f"kept     {item['branch']}: {'; '.join(reasons)}")
            continue
        if not apply:
            print(f"would remove {item['branch']}" + (f" and worktree {item['path']}" if item["path"] else ""))
            continue
        if item.get("project"):
            compose_down(item["project"])
        if item["path"]:
            result = git("worktree", "remove", item["path"])
            if result.returncode != 0:
                hint = removal_hint(result.stderr, item["path"])
                print(f"kept     {item['branch']}: worktree not removed ({result.stderr.strip()})"
                      + (f"\n         {hint}" if hint else ""))
                exit_code = 1
                continue
        result = git("branch", "-d", item["branch"])
        if result.returncode != 0:
            print(f"kept     {item['branch']}: {result.stderr.strip()}")
            exit_code = 1
        else:
            print(f"removed  {item['branch']}")
    trees = worktrees()
    for folder in empty_leftovers(next(iter(trees.values()), "."), trees.values()):
        if apply:
            try:
                folder.rmdir()
            except OSError as error:
                hint = removal_hint(error.strerror or "", folder)
                print(f"kept     empty folder {folder}: {error.strerror}" + (f". {hint}" if hint else ""))
                exit_code = 1
            else:
                print(f"removed  empty folder {folder}")
        else:
            print(f"would remove empty folder {folder}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
