# Summary — Shared MCP server helpers: failure exception, tool wrapper, output limit (#105)

## Goal

The MCP servers (mcp-workspace, mcp-tools-py, mcp-tools-sql, tableau-local-mcp) report
failures and log calls in the same way, and can limit replies with the same code. Each
server chooses whether to limit, and the values. This repo adds the mechanism; the
servers apply it in their own issues (tableau-local-mcp#88, mcp-workspace#528,
mcp-tools-py#360, mcp-tools-sql#117).

## Architectural / design changes

Two new standalone modules and one new dependency between modules:

```
text_limit     (new, stdlib only)   bound_text
tool_wrapper   (new, stdlib only)   ToolFailure, wrap_tool
log_utils  ->  tool_wrapper         (new edge: log_function_call recognises ToolFailure)
```

No cycle: `tool_wrapper` logs through plain `logging`, never through `log_utils`.
`tool_wrapper` does not import `text_limit`: the server passes its own limit function.

### `ToolFailure` (in `tool_wrapper`)

- A direct subclass of `Exception`, meant to be subclassed (mcp-tools-sql maps
  subclasses to exit codes).
- Its message is meant for the caller. Tool functions raise it and need no `mcp` import.

### `wrap_tool` (in `tool_wrapper`)

```python
wrap_tool(fn, *, error_class, name=None, expected=(), limit_text=None,
          max_error_chars=None, log_traceback=False)
```

- No `mcp` dependency (`no_agent_frameworks` contract): the server passes `ToolError` as
  `error_class`, so the `mcp` import path (which changes in `mcp` v2) stays in the server.
- Sync tools get a sync wrapper, async tools an `async def` wrapper (FastMCP checks
  `inspect.iscoroutinefunction` on the wrapper itself). `functools.wraps` keeps name,
  docstring and signature, from which FastMCP builds the schema.
- Both wrappers share one private context manager, `_tool_call`, which does the logging,
  the conversion and the cancelled case. Each wrapper is three lines.
- `ToolFailure` and the types in `expected` → WARNING record →
  `raise error_class(message) from exc`. The message is cut to `max_error_chars` when
  given (no line cap: one-line lists like "Available: a, b, …" must arrive complete).
- Any other exception → ERROR record (traceback only with `log_traceback=True`) →
  re-raised unchanged, not limited.
- Success → INFO record. A `str` result goes through `limit_text` when given; any other
  result is returned unchanged.
- `asyncio.CancelledError` → record "cancelled" with the duration → re-raised.
- Log records: tool name, outcome, duration, exception type name, in the message text.
  Never parameters, never the exception message. Logger: the module's own logger.
- Policy stays in the server: the text limit is off unless the server passes a function
  (`guard_output` in mcp-tools-py, `partial(bound_text, ...)` in tableau-local-mcp).

### `bound_text` (in `text_limit`)

Copied from mcp-tools-py `utils/report_budget.py` with `_cap_line`, `_odd_fences`,
`_fenced`, `_FENCE` (mcp-tools-py#360 removes its copy). Changes:

- Signature `bound_text(text, max_lines, max_chars, *, line_chars, hint=None, keep="both")`:
  all three limits are required; the 500-char line cap is no longer a module constant.
- The hint is added whenever anything was cut, also when only a line was shortened.
- Omitted characters come from prefix sums of the line lengths, computed once, instead of
  re-summing the omitted lines for every dropped line. The rest of the loop is unchanged
  (it only rebuilds at most `max_lines` kept lines).

### `log_function_call` (in `log_utils`)

A `ToolFailure` is logged in one WARNING line without traceback (stdlib and structlog
branches). Other exceptions are logged as before.

## Files created or modified

| Path | Change | Step |
|---|---|---|
| `src/mcp_coder_utils/text_limit.py` | new: `bound_text` and helpers | 1 |
| `tests/test_text_limit.py` | new: tests copied from mcp-tools-py, adapted, plus new cases | 1 |
| `tach.toml` | new module entries; `log_utils` depends on `tool_wrapper` | 1, 2, 3 |
| `src/mcp_coder_utils/tool_wrapper.py` | new: `ToolFailure`, `wrap_tool`, `_tool_call` | 2 |
| `tests/test_tool_wrapper.py` | new: sync and async unit tests | 2 |
| `src/mcp_coder_utils/log_utils.py` | `ToolFailure` handled in `_log_call_error` | 3 |
| `tests/test_log_utils_log_function_call.py` | new test: `ToolFailure` without traceback | 3 |
| `pyproject.toml` | `mcp` added to the `test` extra | 4 |
| `tests/test_tool_wrapper_fastmcp.py` | new: through a real FastMCP client session | 4 |
| `docs/architecture/architecture.md` | package layout | 5 |
| `docs/architecture/enforcement.md` | list of dependencies between modules | 5 |
| `docs/tool-contract.md` | example registers through `wrap_tool`; short wrapper section | 5 |
| `README.md` | module table: `text_limit`, `tool_wrapper` | 5 |

## Steps

1. `text_limit.bound_text` — [step_1.md](step_1.md)
2. `tool_wrapper.ToolFailure` and `wrap_tool` — [step_2.md](step_2.md)
3. `log_function_call` handles `ToolFailure` — [step_3.md](step_3.md)
4. Test through a real FastMCP — [step_4.md](step_4.md)
5. Documentation — [step_5.md](step_5.md)

## Out of scope

- A shared `--log-level` / `--log-file` helper.
- A shared test helper for tool-schema snapshots.
- Any change in the consumer repos.
