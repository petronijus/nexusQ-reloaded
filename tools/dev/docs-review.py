#!/usr/bin/env python3
"""Run the documentation agent on every change before it is pushed.

A docs agent that somebody has to remember is a docs agent that does not run:
in one repo ten releases went out while the README still described the one
before them. So the review is a gate, like the tests:

    tools/dev/docs-review.py run        (`just docs-review`)
        starts the docs agent unattended (`claude -p`) on everything that
        changed since the last review, lets it edit Markdown files only,
        runs the docs check, and records the reviewed state in RECORD
    tools/dev/docs-review.py pre-push   (the git hook)
        refuses to push a commit whose state no review has covered
    tools/dev/docs-review.py status     what is waiting; exits 1 if anything is
    tools/dev/docs-review.py by-hand "<reason>"
        records the state without the agent: for a person, when Claude cannot
        run. The reason stays in RECORD, which is committed.

What counts as covered is the content, not a commit: a fingerprint over every
file that is not documentation, a test or a lockfile (IGNORE). An amended,
rebased or squashed commit with the same files stays covered, and the docs the
agent corrects do not ask for another round.

It is a git hook and not a Claude Code one because a session started in another
directory never loads this repo's `.claude/`, but every push runs the hook.

AGENT is the docs agent's file in .claude/agents/, and IGNORE what cannot make a
document untrue here.
Python >= 3.9, standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import fcntl
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AGENT = "nexusq-docs"
RECORD = ".claude/docs-reviewed"
# fnmatch patterns on repo-relative paths; `*` also matches `/`.
IGNORE = [
    "*.md",
    "docs/*",
    "LICENSE*",
    "tests/*",
    "*/tests/*",
    "test/*",
    "*/test/*",
    "*.lock",
    "*package-lock.json",
    "*pnpm-lock.yaml",
    ".gitattributes",
    ".gitignore",
    "assets/*",
    "nq-captures/*",
    RECORD,
]
TIMEOUT = 30 * 60  # seconds for one run of the agent
LOG_LIMIT = 60_000  # characters of commit messages and of the diff it is handed
DIFF_LIMIT = 300_000
WALK = 300  # commits searched for the last reviewed one
RECORD_HEAD = """\
# States of the code that the docs agent has reviewed (tools/dev/docs-review.py).
# Written by `just docs-review`; commit it with the change. Merges as a union.
"""
VERDICT = {
    "type": "object",
    "properties": {
        "verdict": {"enum": ["updated", "current", "blocked"]},
        "summary": {"type": "string"},
        "changed": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"file": {"type": "string"}, "why": {"type": "string"}},
                "required": ["file", "why"],
            },
        },
        "unresolved": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["verdict", "summary", "changed", "unresolved"],
}
PROMPT = """\
You run unattended, before a push; nobody can answer a question. Make this \
repo's documentation true for the code as it is now.

What changed since your last review ({since}):
- {folder}/changes.md: the commits, the changed files, and `just --list`
- {folder}/changes.diff: the diff{cut}

1. README.md, always: read all of it. Its status, version, feature list, \
commands, layout, stack and counts must be true and must not miss what a \
reader would look for there. Correct what is wrong even when it is older than \
this change.
2. Every other living document this change can have made untrue: AGENTS.md, \
CLAUDE.md, docs/, the READMEs of the touched parts, specs of changed \
interfaces. Search for the names that changed.
3. Leave dated records and released changelog entries alone, and start no new \
document: the record of a change is its author's. A user-visible change without a \
changelog entry goes under `unresolved`.
4. changes.md may list files that also hold unfinished work outside this change. \
Do not document that work, and do not touch the edits it already made to documents.

Check every statement you write against the code. Condense; do not pile up. If \
everything is already true, change nothing: that is a good result.

You have Read, Grep, Glob, and Edit/Write for Markdown files only. There is no \
shell: the docs check runs after you, and commands you would have run are in \
changes.md. Files under .claude/ are closed to you; name what is wrong in them \
under `unresolved`, with file and line, together with any claim you could not \
verify. Verdict: `updated`, `current`, or `blocked` when you could not do the \
review at all (say why in `summary`).{again}
"""


class Failure(Exception):
    """A reason to stop that the person or agent at the prompt can act on."""


def git(*args: str, env: dict | None = None, check: bool = True) -> str:
    run = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        errors="replace",
        env=env and {**os.environ, **env},
    )
    if check and run.returncode:
        raise Failure(f"git {' '.join(args[:2])} failed: {run.stderr.strip()}")
    return run.stdout


# ── States and their fingerprints ────────────────────────────────────────


def counts(path: str) -> bool:
    """Can a change of this file make a document untrue?"""
    return not any(fnmatch.fnmatchcase(path, pattern) for pattern in IGNORE)


def fingerprint(tree: str) -> str:
    entries = git("ls-tree", "-r", "-z", tree).split("\0")
    kept = sorted(e for e in entries if e and counts(e.split("\t", 1)[1]))
    return hashlib.sha256("\0".join(kept).encode()).hexdigest()[:32]


def index_tree() -> str | None:
    """The staged state; None while a merge is unresolved."""
    return git("write-tree", check=False).strip() or None


def worktree_tree() -> str:
    """The files as they are on disk, new ones included, without staging them."""
    index = Path(git("rev-parse", "--git-path", "index").strip())
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp, "index")
        if index.exists():
            shutil.copy2(index, copy)
        env = {"GIT_INDEX_FILE": str(copy)}
        git("add", "-A", env=env)
        return git("write-tree", env=env).strip()


def under_review() -> tuple[str, list[str]]:
    """The state to review, and the files that also hold work left out of it.

    With something staged, that is the commit being made, and the rest of the
    working tree is somebody's unfinished work. With nothing staged, it is the
    working tree.
    """
    staged, on_disk = index_tree(), worktree_tree()
    if not staged or staged == git("rev-parse", "HEAD^{tree}").strip():
        return on_disk, []
    names = git("diff", "--name-only", "-z", "--no-renames", staged, on_disk)
    return staged, [n for n in names.split("\0") if n]


def parse_record(text: str) -> list[list[str]]:
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    return [ln.split(None, 3) for ln in lines]


def record_on_disk() -> list[list[str]]:
    path = Path(RECORD)
    return parse_record(path.read_text(encoding="utf-8")) if path.exists() else []


def last_reviewed(head: str, record: list[list[str]]) -> tuple[str, str]:
    """The newest reviewed ancestor of `head`, and how to name it to a reader."""
    known = {line[0] for line in record}
    commits = git("rev-list", f"--max-count={WALK}", head).split()
    for commit in commits if known else []:
        if fingerprint(commit) in known:
            return commit, f"since {commit[:9]}"
    # Reviewed before it was committed and changed since: the commit it sat on.
    for line in reversed(record):
        if len(line) > 2 and is_ancestor(line[2], head):
            return git("rev-parse", line[2]).strip(), f"since {line[2]}"
    readme = git("log", "-1", "--format=%H", head, "--", "README.md").strip()
    if readme:
        return readme, f"first review: since README.md last changed, {readme[:9]}"
    empty = git("hash-object", "-t", "tree", "/dev/null").strip()
    return empty, "first review: the whole repo"


def is_ancestor(commit: str, head: str) -> bool:
    run = subprocess.run(["git", "merge-base", "--is-ancestor", commit, head], capture_output=True)
    return run.returncode == 0


def changed_files(base: str, tree: str) -> list[str]:
    names = git("diff", "--name-only", "-z", "--no-renames", base, tree).split("\0")
    return [n for n in names if n and counts(n)]


def write_record(prints: list[str], head: str, verdict: str) -> None:
    path = Path(RECORD)
    text = path.read_text(encoding="utf-8") if path.exists() else RECORD_HEAD
    known = {line[0] for line in parse_record(text)}
    today = datetime.date.today().isoformat()
    for one in dict.fromkeys(prints):
        if one not in known:
            text += f"{one} {today} {head[:12]} {verdict}\n"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ── The agent ────────────────────────────────────────────────────────────


def agent_definition() -> tuple[dict, str]:
    """The agent's file as the CLI takes it, and its effort.

    `--restricted` ignores the project's settings and agents, which is the point
    (no hooks, no allow list made for attended work), so it is handed over.
    """
    path = Path(f".claude/agents/{AGENT}.md")
    if not path.exists():
        raise Failure(f"{path} does not exist; set AGENT in {__file__}")
    text = path.read_text(encoding="utf-8")
    parts = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not parts:
        raise Failure(f"{path} has no front matter")
    head = dict(re.findall(r"^(\w+):[ \t]*(\S.*?)[ \t]*$", parts[1], re.M))
    agent = {
        "description": "Keeps the documentation true to the code.",
        "prompt": parts[2],
        "tools": ["Read", "Grep", "Glob", "Edit", "Write"],
        "model": head.get("model", "sonnet"),
    }
    return {AGENT: agent}, head.get("effort", "medium")


def denied_reads() -> list[str]:
    """What the project's settings keep from an agent stays closed to this one."""
    try:
        settings = json.loads(Path(".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in settings.get("permissions", {}).get("deny", []) if "Read(" in r]


def run_agent(folder: Path, prompt: str) -> dict:
    agent, effort = agent_definition()
    (folder / "agent.json").write_text(json.dumps(agent), encoding="utf-8")
    rules = {"permissions": {"deny": denied_reads()}}
    (folder / "settings.json").write_text(json.dumps(rules), encoding="utf-8")
    command = [
        "claude",
        "--print",
        "--restricted",
        "--strict-mcp-config",
        "--no-session-persistence",
        *("--agents", str(folder / "agent.json"), "--agent", AGENT),
        *("--effort", effort),
        *("--settings", str(folder / "settings.json")),
        *("--add-dir", str(folder)),
        *("--allowedTools", "Edit(*.md)", "Write(*.md)"),
        *("--disallowedTools", "Bash", "WebFetch", "WebSearch"),
        *("--output-format", "json", "--json-schema", json.dumps(VERDICT)),
    ]
    # Started from inside a session, it is still a session of its own.
    inherited = ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_SESSION_ID")
    env = {k: v for k, v in os.environ.items() if k not in inherited}
    try:
        run = subprocess.run(
            command,
            input=prompt,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            env=env,
        )
    except subprocess.TimeoutExpired:
        raise Failure(f"the agent did not finish in {TIMEOUT // 60} minutes") from None
    try:
        answer = json.loads(run.stdout)
    except ValueError:
        tail = (run.stderr or run.stdout).strip()[-600:]
        raise Failure(f"claude exited {run.returncode}: {tail}") from None
    answer = answer[-1] if isinstance(answer, list) else answer
    if answer.get("is_error") or not isinstance(answer.get("structured_output"), dict):
        raise Failure(f"the agent failed: {str(answer.get('result'))[-600:]}")
    return answer["structured_output"]


def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "\n[cut here]\n"


def write_material(folder: Path, base: str, tree: str, files: list[str], others: list[str]) -> bool:
    """What the agent reads first. Returns whether the diff had to be cut."""
    log = git("log", "--format=%n%h %cs %s%n%b", f"{base}..HEAD", check=False)
    pending = set(changed_files("HEAD", tree))
    listed = "\n".join(f"- {f}{' (not committed)' * (f in pending)}" for f in files)
    if others:
        listed += "\n\n# Unfinished work outside this change, in\n\n"
        listed += "\n".join(f"- {f}" for f in others)
    recipes = ""
    if shutil.which("just"):
        just = subprocess.run(["just", "--list", "--unsorted"], capture_output=True, text=True)
        recipes = just.stdout
    (folder / "changes.md").write_text(
        f"# Changed files\n\n{listed}\n\n# Commits\n{cut(log, LOG_LIMIT)}\n\n# just --list\n\n{recipes}",
        encoding="utf-8",
    )
    diff = ""
    if files:
        diff = git("diff", "--no-ext-diff", "-M", base, tree, "--", *files)
    (folder / "changes.diff").write_text(cut(diff, DIFF_LIMIT), encoding="utf-8")
    return len(diff) > DIFF_LIMIT


def docs_check() -> str:
    """The findings of the docs check, empty when it passes or there is none."""
    script = Path("tools/dev/docs-check.py")
    if not script.exists():
        return ""
    run = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    return (run.stdout + run.stderr).strip() if run.returncode else ""


def documents() -> dict[str, str]:
    """Every Markdown file's content hash, to see what the agent really changed."""
    names = git("ls-files", "-z", "-co", "--exclude-standard", "*.md").split("\0")
    paths = [Path(n) for n in names if n]
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file() and not p.is_symlink()}


@contextlib.contextmanager
def only_one():
    path = Path(git("rev-parse", "--absolute-git-dir").strip(), "docs-review.lock")
    with path.open("w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Failure("another docs review runs in this repo") from None
        yield


# ── Commands ─────────────────────────────────────────────────────────────


def command_run() -> int:
    if not shutil.which("claude"):
        raise Failure("`claude` is not installed here; push from a machine that has it")
    with only_one(), tempfile.TemporaryDirectory(prefix="docs-review.") as tmp:
        folder = Path(tmp).resolve()
        head = git("rev-parse", "HEAD").strip()
        # What is reviewed is fixed now: another session may write meanwhile.
        tree, others = under_review()
        prints = [fingerprint(head), fingerprint(tree)]
        record = record_on_disk()
        if {line[0] for line in record}.issuperset(prints):
            print("docs-review: this state is already reviewed")
            return 0
        base, since = last_reviewed(head, record)
        files = changed_files(base, tree)
        was_cut = write_material(folder, base, tree, files, others)
        print(
            f"docs-review: {AGENT} reads {len(files)} changed files ({since}) …",
            flush=True,
        )
        note = " (cut: read the other files in the repo)" if was_cut else ""
        started, before, again = time.monotonic(), documents(), ""
        for _ in range(2):
            prompt = PROMPT.format(folder=folder, since=since, cut=note, again=again)
            verdict = run_agent(folder, prompt)
            if verdict["verdict"] == "blocked":
                raise Failure(f"the agent could not review: {verdict['summary']}")
            findings = docs_check()
            if not findings:
                break
            again = f"\n\nYou were here a moment ago, and the docs check now says:\n{findings}\nFix that."
        else:
            raise Failure(f"the docs check still fails after two runs:\n{findings}")
        after = documents()
    changed = sorted(p for p in after if before.get(p) != after[p])
    write_record(prints, head, "updated" if changed else "current")
    print(f"docs-review: done in {time.monotonic() - started:.0f} s. {verdict['summary']}")
    why = {item["file"]: item["why"] for item in verdict["changed"]}
    for path in changed:
        print(f"  changed  {path}: {why.get(path, '')}")
    for item in verdict["unresolved"]:
        print(f"  TO DO    {item}")
    print(f"Read the changes and commit them together with {RECORD}.")
    return 0


def command_by_hand(reason: str) -> int:
    head = git("rev-parse", "HEAD").strip()
    prints = [fingerprint(head), fingerprint(under_review()[0])]
    write_record(prints, head, f"by hand: {' '.join(reason.split())}")
    print(f"docs-review: recorded; commit {RECORD} with the change")
    return 0


def command_status() -> int:
    record = record_on_disk()
    if fingerprint("HEAD") in {line[0] for line in record}:
        return 0
    base, since = last_reviewed("HEAD", record)
    files = changed_files(base, "HEAD")
    print(f"docs-review: {len(files)} changed files wait for {AGENT} ({since}): just docs-review")
    return 1


def command_pre_push(lines: list[str]) -> int:
    refused = False
    for line in lines:
        parts = line.split()
        if len(parts) != 4 or not parts[1].strip("0"):
            continue  # nothing is pushed: a deleted branch
        ref, commit = parts[0], parts[1]
        text = git("show", f"{commit}:{RECORD}", check=False)
        if fingerprint(commit) in {entry[0] for entry in parse_record(text)}:
            continue
        subject = git("log", "-1", "--format=%s", commit).strip()
        if subject.startswith("autosync("):
            # The session is ending and nobody can answer. The next push that is
            # not an autosync covers these changes too, and `status` names them.
            print(f"docs-review: {ref} goes out unreviewed (autosync)")
            continue
        if not shutil.which("claude"):
            print(f"docs-review: {ref} is not reviewed; no `claude` here to do it")
            continue
        refused = True
        print(
            f"docs-review: {AGENT} has not reviewed {ref} ({commit[:9]}).\n"
            f"  Run `just docs-review`, commit what it changed together with {RECORD},\n"
            "  and push again. It reads everything since its last review.",
            file=sys.stderr,
        )
    return 1 if refused else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "status", "pre-push"):
        commands.add_parser(name).add_argument("rest", nargs="*")
    commands.add_parser("by-hand").add_argument("reason")
    args = parser.parse_args()
    try:
        os.chdir(git("rev-parse", "--show-toplevel").strip())
        if args.command == "run":
            return command_run()
        if args.command == "by-hand":
            return command_by_hand(args.reason)
        if args.command == "status":
            return command_status()
        return command_pre_push(sys.stdin.read().splitlines())
    except Failure as failure:
        print(f"docs-review: {failure}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
