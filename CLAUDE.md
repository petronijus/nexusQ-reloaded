@AGENTS.md

## Claude Code in this repo

Project configuration lives in `.claude/` (committed). What it does for you:

- **Hooks** (`.claude/settings.json`):
  - every file you write — with the edit tools or from the shell (`sed -i`,
    `>`, heredocs) — goes through `tools/dev/format.sh`: Python and Dart are
    reformatted, Kotlin fixed, shell run through shellcheck; a complaint it
    cannot fix comes back to you (a Python import you just added is kept for
    the edit that uses it; `just fmt` and the pre-commit hook still drop it if
    it stays unused);
  - writing key material (`private/access/`, WiFi profiles outside `pmos/`, `*.rsa`,
    `.nexus_pw`, keystores), generated files and lockfiles is refused, from
    the shell too, and so is a shell command that prints key material — also when wrapped
    (`sudo -u x cat …`) or reached by a recursive search (`grep -r`; use `rg` or
    `git grep`, which skip gitignored files); a call the guard cannot parse
    is denied;
    editing `kernel/patches/*.patch` by hand asks first;
  - when you finish a turn with code changes, `just check` runs (not while background
    agents of the session are still working: it waits for the turn in which the last one
    reports back); if it fails — it runs in the background, so the reply is not held —
    you are woken with the output in a turn of your own to fix it. There is no
    `check-affected` lane: the components name each other, so a change reaches the whole
    repo.
- **fastboot**: `fastboot flash boot|userdata` and friends are allowed without
  asking; writing the `bootloader` or `xloader` partition — by fastboot, or
  `dd` on the unit — is denied by the guard hook, whatever the allow rules say.
- **Rules** (`.claude/rules/`) load when you read files under `pmos/`,
  `kernel/`, `userspace/` or `companion/app/`.

## Subagents — delegate to them

| Agent | Model / effort | When |
|---|---|---|
| `test-runner` | haiku / low | after code changes and before calling work done; read-only verdict |
| `test-writer` | sonnet / high | when test-runner reports red, and to write tests; pass `model: "opus"` for a cross-layer, racy or flaky failure |
| `fleet-safety-reviewer` | session / high | before committing anything under `pmos/`, `userspace/`, `kernel/`, `scripts/` or `docker-build.sh` |
| `nexusq-docs` | sonnet / medium | to record a finding as a dated note; for a finished change never by hand: `just docs-review` runs it and records the review |
| `nexusq-build` | session | to build the image or the rootfs (it knows the build's failure modes) |
| `nexusq-connect` | session | to find a working link to a booted Q |
| `nexusq-diag` | session | after every flash or upgrade, and to diagnose a unit |
| `stock-parity-auditor` | session | before building a kernel/DTS/driver fix, to compare with stock |
| `nexusq-ios-release` | session | to ship the app's iOS build to TestFlight |

Each agent runs on the cheapest model that matches the session's result;
the reviewer keeps the session model. Escalate one call with the Agent
tool's `model` parameter rather than editing the frontmatter.

## Docs

When a change is finished and about to be committed for a push, run
`just docs-review` in the background (minutes; it edits Markdown files only).
Read what it changed, settle its `TO DO` lines yourself (it cannot write under
`.claude/`), and commit all of it with `.claude/docs-reviewed`. The pre-push
hook refuses the push otherwise, from any session or directory; it lets through
only an autosync and a machine without `claude`.

## Committing

When Petr asks to run the checks and commit a stretch of work, follow the
global `commit-in-background` skill: snapshot the finished tree, let a
background agent (haiku for a fully written plan, sonnet when it must split
hunks or write tests) make small commits and verify each one in its own
git worktree (`just ci` after the last), keep working meanwhile, then adopt
its commits with `git reset --mixed`. Small diffs are committed inline.
Never push without its own word.

## Skills

- `/nexusq-build`, `/nexusq-connect`, `/nexusq-ios-release` — hand the job to
  the agent of the same name.
- `/nexusq-diag` — the full diagnostic procedure and its fault catalogue.
