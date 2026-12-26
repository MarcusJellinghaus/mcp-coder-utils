# Step 5 — Documentation

## LLM prompt

Read `pr_info/steps/summary.md`, then implement this step (`pr_info/steps/step_5.md`).
Documentation only; no code changes. Keep each addition short and in the style of the
surrounding text. One commit.

## WHERE

- `docs/architecture/architecture.md` — package layout: add `text_limit.py` and
  `tool_wrapper.py` in alphabetical order.
- `docs/architecture/enforcement.md` — "Independence between modules": the dependency list
  reads `log_utils` -> `redaction`, `tool_wrapper`.
- `docs/tool-contract.md`:
  - Example: the MCP consumer loop registers through the wrapper:
    ```python
    from mcp.server.fastmcp.exceptions import ToolError
    from mcp_coder_utils.tool_wrapper import wrap_tool

    for spec in collector:
        mcp.add_tool(
            wrap_tool(spec.fn, error_class=ToolError, name=spec.name),
            name=spec.name,
            description=spec.description,
        )
    ```
  - New short section "Failures and the tool wrapper": tool functions raise `ToolFailure`
    (no `mcp` import); the server wraps each tool with `wrap_tool`, passing its own error
    class, and optionally `expected`, `limit_text` (e.g. `partial(bound_text, ...)`),
    `max_error_chars`, `log_traceback`. State: what is logged (name, outcome, duration,
    exception type; never parameters or messages), that unexpected exceptions pass through
    unchanged, that non-text results pass through, and that both limits are off unless
    given.
- `README.md` — module table, two rows:
  - `text_limit` — Bound text to line and character limits, keeping head and tail and
    balancing code fences (`bound_text`).
  - `tool_wrapper` — Report expected tool failures as the server's error class, limit
    replies and log each call (`ToolFailure`, `wrap_tool`); see [Tool contract](#tool-contract).
  - `log_utils` row unchanged.

## WHAT / HOW / ALGORITHM / DATA

None (documentation only).

## TESTS

None. Slow or integration tests: none.
