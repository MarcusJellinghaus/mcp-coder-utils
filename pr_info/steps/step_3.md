# Step 3 — `log_function_call` logs a `ToolFailure` without traceback

## LLM prompt

Read `pr_info/steps/summary.md`, then implement this step (`pr_info/steps/step_3.md`).
Write the test first, then the code. Change only the error branch of
`log_function_call`; everything else in `log_utils` stays as it is. One commit.

## WHERE

- Modified: `src/mcp_coder_utils/log_utils.py` — `_log_call_error` inside
  `log_function_call`.
- Modified: `tests/test_log_utils_log_function_call.py`
- Modified: `tach.toml`:
  - `mcp_coder_utils.log_utils` `depends_on` gains `{ path = "mcp_coder_utils.tool_wrapper" }`.
  - Header comment: the dependency list reads `log_utils -> redaction, tool_wrapper`.

## WHAT

No new functions and no signature change. `_log_call_error(error, ...)` branches on
`isinstance(error, ToolFailure)`.

## HOW

`from mcp_coder_utils.tool_wrapper import ToolFailure` at the top of `log_utils.py`.
No cycle: `tool_wrapper` does not import `log_utils`.

## ALGORITHM

```
if isinstance(error, ToolFailure):
    if has_structured: structlogger.warning("Function failed", function=..., execution_time_ms=...,
                                            error_type=..., error_message=str(error), module=..., lineno=...)   # no exc_info
    func_logger.warning("%s FAILED: %s: %s (%sms)", func_name, type(error).__name__, str(error), elapsed_ms)  # no exc_info
    return
# existing ERROR + exc_info=True code, unchanged
```

## DATA

Unchanged: the decorator returns the function's result or re-raises the exception.

## TESTS

`tests/test_log_utils_log_function_call.py`, new tests (use `caplog`, sync and async):

- A decorated function raising `ToolFailure("not found")`: the exception is re-raised
  unchanged; exactly one record from the decorator at WARNING for the failure; that record
  has `exc_info` unset (no traceback).
- A subclass of `ToolFailure`: same.
- Structlog branch: following the existing pattern in this file, patch
  `mcp_coder_utils.log_utils.structlog` and add a `FileHandler` to the root logger so
  `has_structured` is True; a decorated function raising `ToolFailure` → the mocked
  `structlogger.warning` is called without `exc_info`, and `structlogger.error` is not
  called.
- Regression: a `RuntimeError` is still logged at ERROR with `exc_info` (only if no
  existing test already covers it).

Slow or integration tests: none.
