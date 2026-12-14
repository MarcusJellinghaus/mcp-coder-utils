# Summary — #96 log_utils: add a UTC-aware ISO timestamp to the JSON file sink

## Goal

Every JSON line written by the file sink of `setup_logging(..., log_file=...)` gains a
`timestamp` key: an aware UTC ISO 8601 string (e.g. `"2026-12-14T08:29:59.162000+00:00"`).
Today the only time field is `asctime`, which is naive local time, so a log read on
another machine (or compared with Jenkins UTC build times) can't be placed in time.

## Architectural / design changes

- **Mechanism only, no new API.** The file sink's `JsonFormatter` (python-json-logger)
  is constructed with `timestamp=True`. The library adds
  `datetime.fromtimestamp(record.created, tz=timezone.utc)` as the **last** key, and its
  JSON encoder serialises it with `isoformat()`. No custom formatter, no new function,
  no signature change.
- **Backward compatible.** The `fmt` string is unchanged, so all seven existing keys stay
  (`asctime`, `levelname`, `name`, `message`, `module`, `funcName`, `lineno`). Readers of
  `asctime` keep working; the new key is purely additive.
- **Scope.** Only the file sink changes. The console sink (`CleanFormatter` /
  `ExtraFieldsFormatter`) and the structlog configuration are untouched.
- **Consumers.** Every caller of `setup_logging(log_file=...)` (mcp-coder, mcp-workspace,
  mcp-tools-py) gets the key on its next install. mcp_coder#1837 reads `timestamp`,
  `name`, `message` as its interface.
- **Known properties (not bugs, don't test against them):**
  - `isoformat()` omits microseconds when they are zero → readers use
    `datetime.fromisoformat`, tests never compare exact strings.
  - `asctime` and `timestamp` can differ by 1 ms → never assert they agree.
  - A caller-supplied `timestamp` (via `extra=` or a dict message) is overwritten by the
    formatter; no such caller exists.

## Files

| Action | Path |
|--------|------|
| Modify | `src/mcp_coder_utils/log_utils.py` — `setup_logging`: add `timestamp=True` to the file sink's `JsonFormatter`; replace the stale comment above it |
| Modify | `tests/test_log_utils_setup.py` — one new test in `TestSetupLogging` |

No files or folders are created (besides these plan files). No docs change: nothing in
`docs/` or the READMEs describes the JSON file keys.

## Steps

1. [step_1.md](./step_1.md) — test + `timestamp=True` on the file sink (one commit).
