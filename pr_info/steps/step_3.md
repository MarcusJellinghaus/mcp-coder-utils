# Step 3 — Rules text: pylint isn't a local gate

See `pr_info/steps/summary.md` for context (issue #98, decisions 1, 2, 6, 7).

## LLM prompt

> Read `pr_info/steps/summary.md` and this file (`pr_info/steps/step_3.md`). Implement only this step: make the four text edits below (`.claude/CLAUDE.md`, `.claude/knowledge_base/python.md`, `docs/architecture/enforcement.md`, `.claude/skills/rebase/SKILL.md`), run the project's checks, and make exactly one commit.

## Precondition

The MCP file tools must be able to write these files. If a write is refused, write one line naming the refused file to `pr_info/.blocked.txt` and stop. Do not fall back to native Edit/Write or a shell.

## WHERE

- `.claude/CLAUDE.md`: section "## Code quality checks"
- `.claude/knowledge_base/python.md`: whole file
- `docs/architecture/enforcement.md`: the pylint `R0401` sentence (about line 23)
- `.claude/skills/rebase/SKILL.md`: allowed-tools list (about line 19) and Workflow step 5 (about line 75)

## WHAT

### 1. `.claude/CLAUDE.md` (decision 1)

Replace the code block in "Code quality checks":

```
mcp__mcp-tools-py__run_pylint_check
mcp__mcp-tools-py__run_pytest_check
mcp__mcp-tools-py__run_mypy_check
```

with:

```
mcp__mcp-tools-py__run_mypy_check
mcp__mcp-tools-py__run_ruff_check
mcp__mcp-tools-py__run_pytest_check
```

Between "All checks must pass before proceeding." and the `**Ruff:**` line, insert this paragraph verbatim (with blank lines around it):

```
**Pylint:** runs in CI only, on every push — not per change, and not in the local check gates (`implement_final`, `mcp-coder rebase`). Run `mcp__mcp-tools-py__run_pylint_check` only when CI reports a pylint finding, or when the issue or the user asks for it. A check list in a plan step or tracker sub-task does not count as asking.
```

Keep the existing `**Ruff:**` and `**Pytest:**` lines unchanged.

### 2. `.claude/knowledge_base/python.md` (decision 2)

Overwrite the whole file with mcp_coder `main`'s copy (read via `read_reference_file(reference_name="mcp_coder", file_path=".claude/knowledge_base/python.md")`). At planning time it was exactly:

````markdown
# Python Guidelines

For repos with the `mcp-tools-py` toolkit. Skills and agents name steps by purpose; here they map to these tools.

## Tools by purpose

- **Checks:** mypy, ruff, pylint (`run_mypy_check`, `run_ruff_check`, `run_pylint_check`). pylint is not part of the local check gates. Run it only when CI reports a pylint finding, or when the issue or the user asks for it.
- **Tests:** pytest (`run_pytest_check`), with the arguments and marker filters CLAUDE.md requires.
- **Format:** `run_format_code`.
- **Dead code and architecture:** vulture (`run_vulture_check`), import-linter (`run_lint_imports_check`), tach (`run_tach_check`). The implementation-review supervisor runs vulture and lint-imports itself before its final status: import-contract violations go to the user (fixes may move code between layers); simple vulture whitelist additions go to `code-engineer`, then re-run until clean.
- **Refactoring:** `move_symbol`, `move_module` (they update imports), `rename_symbol`.

## Conventions

- **f-strings are preferred.**
- **Use type hint syntax appropriate for the project's minimum supported Python version.**
- **Conditional imports only for declared optional extras.** A dependency the project declares as an optional extra gets a guarded import (inside the function, or `try`/`except ImportError`) that raises with an install hint naming the extra. For anything else, don't add conditional imports: if a dependency is missing, stop and escalate to the user rather than working around it.
- **Function-local imports need a reason** (repos selecting ruff `PLC0415`): import at module level; otherwise mark the import's first line `# noqa: PLC0415  # <reason>` with one of `optional extra`, `provider loading`, `import cycle`, `startup`. Don't import inside a function just so tests can patch the defining module — patch the name where it is looked up.
- **Tests for optional resources should skip, not fake.** When a test depends on something that may not be available (an optional SDK, a database, an API, a CLI tool), use `pytest.importorskip` or `pytest.mark.skipif` to skip transparently. Don't mock the resource just to make the test run everywhere — skipping is honest and avoids false confidence.
- **Test layout:** tests for `src/foo/bar.py` go in `tests/foo/test_bar.py`.
- **Config names:** the dependency manifest is `pyproject.toml` (dependencies, extras, `[tool.*]` check config such as mypy overrides); architecture-check config is `.importlinter` and `tach.toml`. Apply requirement changes during planning so implementation starts in the updated Python environment.

## Refactoring

- Allowed edits in a pure move include `try/except ImportError` optional-import blocks and the `__init__.py` / `conftest.py` files the move needs.
- Import cycles: pylint `R0401` counts function-local imports as edges, but not `if TYPE_CHECKING:` imports. A shared runtime value (e.g. a NamedTuple) goes in a dependency-free module such as `types.py`.
- Verifying a pure move: pytest test count and markers, `patch` targets that resolve but patch nothing, fixtures no longer applied.
````

If the reference read returns different content, copy the reference content: the issue says "copy from mcp_coder's `main`". If the reference is unreadable, use the text above.

### 3. `docs/architecture/enforcement.md` (decision 6)

In the pylint `R0401` sentence, replace `and also runs locally` with `and runs in CI on every push`. Nothing else changes.

### 4. `.claude/skills/rebase/SKILL.md` (decision 7)

- Allowed tools: `  - mcp__mcp-tools-py__run_pylint_check` → `  - mcp__mcp-tools-py__run_ruff_check` (same position).
- Workflow step 5: `` `mcp__mcp-tools-py__run_pylint_check` `` → `` `mcp__mcp-tools-py__run_ruff_check` ``, so the line reads:
  `` 5. Run code checks: `mcp__mcp-tools-py__run_pytest_check`, `mcp__mcp-tools-py__run_ruff_check`, `mcp__mcp-tools-py__run_mypy_check` ``

Only these two spots. The rest of the skill stays (out of scope).

## HOW

- Do not touch `.claude/settings.local.json` or any agent's allowed tools; they keep `run_pylint_check`.
- Do not edit other stale `.claude/` files (see summary, Out of scope).

## ALGORITHM

```
edit CLAUDE.md: reorder/swap check list; insert Pylint paragraph before **Ruff:**
overwrite python.md with mcp_coder main copy
edit enforcement.md: one phrase
edit rebase SKILL.md: two run_pylint_check → run_ruff_check
run the project's checks; commit with message naming python.md's extra conventions
```

## DATA

None.

## Tests

None: no test pins CLAUDE.md, the docs, or the skill.

## Commit message

```
docs: pylint runs in CI only; ruff in the local check list

- CLAUDE.md: per-change checks are mypy, ruff, pytest; add the Pylint
  rule (run only when CI reports a finding or when asked).
- enforcement.md: pylint R0401 runs in CI on every push.
- rebase skill: run_pylint_check -> run_ruff_check (allowed tools and
  step 5 check list).
- python.md: copied from mcp_coder main. Besides the pylint note this
  brings unrelated convention changes: "Tools by purpose" section,
  conditional imports only for declared optional extras, the PLC0415
  function-local-import rule (inert here: PLC0415 not selected),
  test-layout and config-name bullets, and a Refactoring section.
```
