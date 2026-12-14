# Task Status Tracker

## Instructions for LLM

This tracks **Feature Implementation** consisting of multiple **Tasks**.

**Summary:** See [summary.md](./steps/summary.md) for implementation overview.

**How to update tasks:**

1. Change [ ] to [x] when implementation step is fully complete (code + checks pass)
2. Change [x] to [ ] if task needs to be reopened
3. Add brief notes in the linked detail files if needed
4. Keep it simple - just GitHub-style checkboxes

**Task format:**

- [x] = Task complete (code + all checks pass)
- [ ] = Task not complete
- Each task links to a detail file in steps/ folder

---

## Tasks

### Step 1: ruff `PLE`/`PLW`, pylint `W0603` disabled — [step_1.md](./steps/step_1.md)

- [ ] Implementation: `pyproject.toml` ruff `select` gains `PLE`, `PLW` (replacing `PLW1510`, `PLE2502`); pylint disables `W0603`; resolve any ruff `PLE`/`PLW` hits
- [ ] Quality checks — fix all issues
- [ ] Commit message prepared

### Step 2: CI pylint with `--jobs 0` — [step_2.md](./steps/step_2.md)

- [ ] Implementation: `.github/workflows/ci.yml` `pylint` matrix entry runs `pylint --jobs 0 ./src ./tests`
- [ ] Quality checks — fix all issues
- [ ] Commit message prepared

### Step 3: Rules text — pylint isn't a local gate — [step_3.md](./steps/step_3.md)

- [ ] Implementation: `.claude/CLAUDE.md` check list + **Pylint:** paragraph; `.claude/knowledge_base/python.md` copied from mcp_coder `main`; `docs/architecture/enforcement.md` R0401 phrase; `.claude/skills/rebase/SKILL.md` `run_pylint_check` → `run_ruff_check`
- [ ] Quality checks — fix all issues
- [ ] Commit message prepared

## Pull Request

- [ ] PR review: review the full branch diff against `main`; address findings
- [ ] PR summary prepared
