# Summary — #98: pylint only in CI, ruff while developing

Propagation of MarcusJellinghaus/mcp_coder#1860 (PR mcp_coder#1880) to this repo.
Toolkit side: MarcusJellinghaus/mcp-tools-py#335 removed pylint from `check@quick` / `check@standard`.

## Goal

- pylint runs in CI only (already on every push), now in parallel (`--jobs 0`).
- ruff takes over pylint's error/warning checks while developing: `select` gains `PLE` and `PLW`.
- The rules text (CLAUDE.md, `python.md`, enforcement doc, rebase skill) says pylint isn't a local gate.

## Architectural / design changes

No Python code changes, and no public API change. What changes is the check setup:

| Concern | Before | After |
|---|---|---|
| pylint E/W checks while developing | `run_pylint_check` after every change | ruff `PLE` + `PLW` via `run_ruff_check` |
| pylint | local and CI | CI only (every push), `--jobs 0` |
| ruff `PL*` selection | single codes `PLW1510`, `PLE2502` | prefixes `PLE`, `PLW` (still not `PL`, which would enable `PLR`) |
| pylint `W0603` global-statement | enabled | disabled, owned by ruff `PLW0603` (same pattern as `W0611` → `F401`) |
| per-change check list in CLAUDE.md | pylint, pytest, mypy | mypy, ruff, pytest, plus a **Pylint:** rule paragraph |

Design notes:
- Mechanism vs. policy: pylint config stays in `pyproject.toml`. Parallelism goes on the CI command, not as `jobs` in `[tool.pylint.*]`, because mcp-tools-py#333 reads that setting.
- `explicit-preview-rules = true` stays, so preview rules such as `PLW1514` remain off.
- Measured before planning: `run_ruff_check(select=["PLE","PLW"], target_directories=["src","tests","tools"])` → **0 hits**. The config change needs no code fixes.
- `.claude/settings.local.json` and the agents keep `run_pylint_check` allowed, for when CI reports a finding.
- Issue references copied from mcp_coder are written as `mcp_coder#…`; a bare `#1860` here would point to an unrelated issue in this repo.

## Files modified

No files or folders are created (apart from `pr_info/steps/`).

| File | Step | Change |
|---|---|---|
| `pyproject.toml` | 1 | ruff `select`: `PLE`, `PLW` replace `PLW1510`, `PLE2502` and their comments; pylint: disable `W0603` |
| `.github/workflows/ci.yml` | 2 | `pylint` matrix entry: `--jobs 0` |
| `.claude/CLAUDE.md` | 3 | "Code quality checks" list + **Pylint:** paragraph |
| `.claude/knowledge_base/python.md` | 3 | replaced by mcp_coder `main` copy |
| `docs/architecture/enforcement.md` | 3 | pylint `R0401`: "runs in CI on every push" |
| `.claude/skills/rebase/SKILL.md` | 3 | `run_pylint_check` → `run_ruff_check` (allowed tools + Workflow step 5) |

## Steps

1. `step_1.md`: ruff `PLE`/`PLW` and pylint `W0603` in `pyproject.toml`.
2. `step_2.md`: CI pylint `--jobs 0`.
3. `step_3.md`: rules text: CLAUDE.md, `python.md`, enforcement doc, rebase skill.

## TDD note

No test pins the ruff `select` list, `ci.yml`, or the docs (issue constraint), and none would add value. Steps add no tests. The project's checks, ruff above all, verify the config change.

## Out of scope

- Other stale deployed `.claude/` files that still mention local pylint (`implement_direct`, `implementation_finalise`, `pr_comment_triage`, `code-engineer`, `refactoring_principles.md`, `planning_principles.md`, the rest of the rebase skill). They change with the next full redeploy.
- After merge (manual): confirm that a feature-branch CI run shows pylint with `--jobs 0`, and that `pylint` is listed in GitHub required checks if those are enabled.
