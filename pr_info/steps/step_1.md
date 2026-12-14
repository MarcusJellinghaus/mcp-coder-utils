# Step 1 — ruff `PLE`/`PLW`, pylint `W0603` disabled

See `pr_info/steps/summary.md` for context (issue #98, decisions 3 and 4).

## LLM prompt

> Read `pr_info/steps/summary.md` and this file (`pr_info/steps/step_1.md`). Implement only this step: edit `pyproject.toml` as specified below, measure and resolve any ruff `PLE`/`PLW` hits, run the project's checks, and make exactly one commit.

## WHERE

- `pyproject.toml`: `[tool.ruff.lint] select` and `[tool.pylint.messages_control] disable`.

## WHAT

No functions. Config only.

### 1. `[tool.ruff.lint] select`

Remove these four lines:

```toml
    # PLW1510 only: the PL prefix would re-enable pylint's disabled R category (PLR09xx).
    "PLW1510",
    # PLE2502 bidirectional-unicode: covers bandit B613 (trojansource), which has no S port.
    "PLE2502",
```

In the same place (between `"S",` and `"UP",`), insert:

```toml
    # PLE and PLW: ruff takes over pylint's E/W checks while developing, because
    # pylint runs only in CI (mcp_coder#1860).
    # Not PL as a whole: PL would also enable PLR, pylint's refactor
    # category, which is off here (mcp_coder#1163).
    # PLE includes PLE2502 bidirectional-unicode: covers bandit B613 (trojansource), which has no S port.
    "PLE",
    "PLW",
```

Keep `preview = true` and `explicit-preview-rules = true` unchanged. Do not add `"PL"`.

### 2. `[tool.pylint.messages_control] disable`

Directly after the `"W0611",` line, insert:

```toml
    "W0603",   # global-statement — owned by ruff PLW0603
```

## HOW

- Issue references must stay qualified as `mcp_coder#…`, never a bare `#1860` / `#1163`.
- `jobs` is **not** added to `[tool.pylint.*]`; parallelism goes on the CI command (step 2).

## ALGORITHM

```
edit select: replace PLW1510/PLE2502 block with comment block + "PLE", "PLW"
edit pylint disable: add W0603 after W0611
measure: run_ruff_check(select=["PLE","PLW"], target_directories=["src","tests","tools"])
for each hit: refactor, or add "# noqa: <code>  # <reason>"   (expected: 0 hits)
run the project's checks; ruff must be clean on src, tests and tools
commit
```

## DATA

None. Expected measurement result: "No ruff issues found." (measured at planning: 0 hits).

## Tests

None added: no test pins the ruff `select` list. Any hit fix goes in this same commit (issue constraint).

## Commit message

```
chore(lint): ruff selects PLE and PLW; pylint W0603 owned by ruff

Ruff takes over pylint's E/W checks while developing; pylint runs in
CI only (mcp_coder#1860). PLE/PLW replace the single codes PLW1510 and
PLE2502. W0603 is disabled in pylint as owned by ruff PLW0603, aligned
with mcp_coder.
```
