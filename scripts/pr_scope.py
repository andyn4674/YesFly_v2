"""Decide whether a pull request changes only documentation.

`classify(paths)` is a whitelist: a non-empty list in which every path is README.md at the
repository root or lies under docs/ or tasks/ is "docs-only". Everything else, and anything
uncertain, is "full". The command line takes the PR base and head SHAs, lists the changed paths
and writes `docs_only=true` or `docs_only=false` to $GITHUB_OUTPUT when it is set. CI runs the
base branch's copy, so a PR cannot change the rule that judges it. Any error means full.
"""

import os
import re
import subprocess
import sys

DOCS_ONLY = "docs-only"
FULL = "full"
PREFIXES = ("docs/", "tasks/")
SHA = re.compile(r"^[0-9a-fA-F]{7,64}$")
# Control characters, quotes and backslashes make a path form that shells and tools treat differently.
UNCERTAIN = re.compile(r"[\x00-\x1f\x7f\\\"']")


class ScopeError(Exception):
    """The changed paths could not be determined."""


def in_whitelist(path):
    """True only for a plain path that is the root README.md or lies under docs/ or tasks/."""
    if not path or path.startswith("/") or ".." in path or UNCERTAIN.search(path):
        return False
    if path == "README.md":
        return True
    for prefix in PREFIXES:
        if path.startswith(prefix):
            parts = path[len(prefix):].split("/")
            return all(part not in ("", ".") for part in parts)
    return False


def forcing_paths(paths):
    """The paths that force the full path."""
    return [path for path in paths if not in_whitelist(path)]


def classify(paths):
    paths = list(paths)
    if not paths or forcing_paths(paths):
        return FULL
    return DOCS_ONLY


def changed_paths(base, head, cwd=None):
    """Paths changed on head since its merge base with base. Both sides of a rename are listed."""
    for sha in (base, head):
        if not sha or not SHA.match(sha):
            raise ScopeError(f"{sha!r} is not a commit SHA")
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}"],
        cwd=cwd, capture_output=True, check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ScopeError(f"git diff {base}...{head} failed: {detail}")
    return [p for p in result.stdout.decode("utf-8", errors="replace").split("\0") if p]


def decide(base, head, cwd=None):
    """(scope, message). Any failure gives the full path with the reason."""
    try:
        paths = changed_paths(base, head, cwd=cwd)
    except (ScopeError, OSError) as error:
        return FULL, f"Scope is full: could not determine the changed paths ({error})."
    if not paths:
        return FULL, "Scope is full: the diff lists no changed paths."
    forcing = forcing_paths(paths)
    if forcing:
        return FULL, "Scope is full: these changed paths are not docs, tasks or the root README: " + ", ".join(forcing)
    return DOCS_ONLY, f"Scope is docs-only: all {len(paths)} changed paths are under docs/ or tasks/ or are the root README.md."


def main(argv, env=None):
    env = os.environ if env is None else env
    args = argv[1:]
    base, head = (args + ["", ""])[:2]
    if base and head:
        scope, message = decide(base, head)
    else:
        scope, message = FULL, "Scope is full: no pull request base and head SHAs were given."
    print(message)
    output = env.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"docs_only={'true' if scope == DOCS_ONLY else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
