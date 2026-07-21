# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is a **spec / blueprint repository, not yet a built project**. It currently contains only two paired Chinese-language documents. There is no code, no `git` repo, and no build tooling here yet — the intended deliverable is a runnable `qc-demo` repository that these documents describe how to build.

- **`quality-control-standard.md`** — the *rules and rationale*: 12 QC rules (R1–R12), each written as **规则 (rule) → 好处 (benefit) → 实操 (how) **, plus which enforcement layer it belongs to. Read this to understand *what each quality gate defends against and why*.
- **`qc-demo-blueprint.md`** — the *build plan*: exact target file tree, verbatim contents of the gate scripts, build order, and how to demo each rule blocking a bad change / passing a good one. Read this to understand *what to build and in what order*.

When asked to "build the demo," follow the blueprint's build steps (§5) and drive to its acceptance checklist (§7 — everything green).

## Core mental model

Everything traces back to two principles from the standard: **"能自动挡的不靠自觉" (automate what can be gated) and "能验证的不靠猜测" (verify, don't guess).** Two structural dimensions organize the whole design — internalize both before editing:

**Three enforcement layers (A/B/C)** — a rule is only "landed" if it can't be skipped:
- **A — local hooks** (`.pre-commit-config.yaml`): fast feedback, but *bypassable* via `--no-verify`.
- **B — GitHub Actions CI** (`.github/workflows/ci.yml`): authoritative, mirrors the local checks, *not* bypassable.
- **C — branch protection Rulesets**: require PR + passing CI to merge, block direct pushes to `main`, no bypass list.

The pattern is that A and B run **the same checks** — so a locally-skipped gate is still caught by CI. Any new gate script must be wired into *both* `.pre-commit-config.yaml` and `ci.yml`.

**Two demo tiers:**
- **Tier 1 (offline, no network)** — pre-commit gates + pytest + probe. Fully demonstrable locally; deliver this first.
- **Tier 2 (needs GitHub + `gh auth login`)** — CI gate + branch protection. Optional; only after Tier 1 is green.

## Target commands (from the blueprint's Makefile, §4.9)

Once the demo is built, these are the entry points:

```
make setup   # pip install deps + pre-commit install (also --hook-type pre-push)
make check   # pre-commit run --all-files && pytest -q && python scripts/probe.py --check
make demo    # bash demo/run_demo.sh — drives each gate: bad change → capture block → restore
```

Run a single test: `pytest tests/test_calc.py -q` (or `pytest tests/test_calc.py::test_name`).

Prerequisites: `python 3.11+ / pip / git / bash`; `pre-commit ruff pytest`. Tier 2 additionally needs `gh` authenticated.

## Gate architecture (how the rules map to files)

The gates are the point of the repo — keep business code (`calc.py`, `scope.py`, `prompt.py`) minimal and correct; put the effort into making each gate visibly block. Mapping of rule → mechanism:

- **R1 compile** — `python -m py_compile` (pre-commit) + `compileall` (CI).
- **R2 lint** — `ruff check` on changed files (pre-commit) + `ruff check .` (CI).
- **R3 no magic string** — `scripts/gate_magic_string.sh` greps for `status="both"` where an enum should be used; scans staged diff locally, whole `src/` under CI.
- **R4 TDD companion** — `scripts/gate_tdd.sh`: `src/` changed but `tests/` not → block. Local (pre-commit) diffs the staged set; **CI runs it too** (compares against the PR base branch, so `--no-verify` can no longer skip it). Also enforced semantically by AI review (tdd-companion). Escape hatch: `SKIP_TDD_CHECK=1` (must be justified in the commit message).
- **Diff coverage** — CI runs `pytest --cov=src` then `diff-cover --fail-under=90`: newly added `src/` lines must be covered by tests. PR-only (needs base branch to diff).
- **R5 guard tests** — `tests/test_guards.py` pins invariants (template size cap, enum completeness); `scripts/check_dead_links.py` rglobs `*.md` and asserts every `](*.md)` target exists.
- **R6 regression** — `tests/test_regression.py`: reproduces a fixed bug (e.g. divide-by-zero once returned `None`, now must raise) and guards it forever.
- **R7 verification probe** — `scripts/probe.py` with a deterministic offline `fake_model`; quantifies a metric before/after; `--check` returns exit 0/1 for CI. In a real project the mock is swapped for a real LLM call.
- **R11 no silent except** — `scripts/gate_except_pass.sh` greps for `except: pass` with no logging.
- **R12 LLM prompt QC** — a guard test asserting `prompt.py`'s template contains *rules only, no worked examples* (examples get parroted/固化 by models).
- **R9 AI review** — `scripts/ai_review.py` (review bot) + `.github/workflows/ai-review.yml`. Reviews the PR diff against a fixed checklist (silent-except, broad-except, magic scope string, `eval`/`exec`, bare-pass) plus a **tdd-companion** check (src changed without a matching tests change). Only inspects `.py` files (skips docs). Dual-mode: uses real Claude (haiku) when `ANTHROPIC_API_KEY` secret is set, else a deterministic rule checklist. Runs as required status check `ai-review`; REQUEST CHANGES → check red → merge blocked.
- **R10 no direct push / CI gate** — Tier 2, enforced by Ruleset + required status checks `qc` and `ai-review`.

## Deployment status (live)

This repo is **already deployed and demonstrated** on GitHub:
- Repo: `https://github.com/donglinhan-max/qc-demo` (public, account `donglinhan-max`)
- Branch protection Ruleset id `19307779` on `main`: required PR, required checks **`qc` + `ai-review`**, non-fast-forward, no deletion, no bypass.
- Two CI workflows on every PR: `qc` (R1/R2/R3/R11/R5/R6/R12/R7 + R4 TDD companion + diff coverage) and `ai-review` (R9 + tdd-companion). `qc` uses `fetch-depth: 0` so the TDD/coverage gates can diff against the base branch.
- Verified live: direct push to `main` rejected (`GH013`); a CI-failing PR is `BLOCKED`; `--no-verify` bypasses local hooks but CI still blocks; `eval()` passes `qc` but `ai-review` catches it.

To run git remote operations, note `~/.gitconfig` has stale token-injecting `insteadOf` rules for github.com — use an explicit `https://x-access-token:$(gh auth token)@github.com/...` URL to bypass them.

## Working conventions specific to this repo

- The two documents are **a matched pair and cross-reference each other** — the dead-link scanner (R5) will fail if a `](*.md)` link is broken, so keep filenames and relative links intact when editing either doc.
- Gate scripts are the contract; if a script doesn't run in your environment, the blueprint's rule (§8) is: **adjust the implementation to still "block bad, pass good" — do not weaken the acceptance target.**
- Shell gate scripts need `chmod +x` after creation (`scripts/*.sh`, `demo/run_demo.sh`).
- Demo bad-samples live in `demo/fixtures/` and must **not** enter the normal build/test path — they exist only to be copied in, blocked, and reverted.
