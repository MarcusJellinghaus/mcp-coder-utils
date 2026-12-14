# Step 1 — UTC `timestamp` key on the JSON file sink

## LLM prompt

> Read `pr_info/steps/summary.md`, then implement `pr_info/steps/step_1.md` (this file)
> for issue #96. Follow TDD: write the test first and see it fail, then make the
> one-line change in `log_utils.py`. Keep the change minimal — no new functions, no
> docstring edits, no changes to the console sink or structlog config. Run the project's
> required checks, then produce exactly one commit containing the test and the
> implementation.

## Precondition

`setup_logging` in `src/mcp_coder_utils/log_utils.py` builds the file sink with
`JsonFormatter(fmt="%(asctime)s %(levelname)s %(name)s %(message)s %(module)s %(funcName)s %(lineno)d")`
and no `timestamp` argument. If it doesn't (already changed, or a different formatter),
write one line to `pr_info/.blocked.txt` and stop.

## 1. Test (write first, must fail before the change)

**WHERE:** `tests/test_log_utils_setup.py`, class `TestSetupLogging`.

**WHAT:**

```python
def test_file_sink_writes_utc_timestamp(
    self, clean_root_logger: Callable[[], logging.Logger], tmp_path: Path
) -> None:
    """The JSON file sink adds an aware UTC ISO 'timestamp' after the existing keys."""
```

**HOW:** add `import json` and `from datetime import datetime, timedelta, timezone` to the
module imports. Use the existing `clean_root_logger` fixture (call it as the first
statement) and `tmp_path`.

**ALGORITHM:**

```
root_logger = clean_root_logger()
log_file = tmp_path / "logs" / "test.log"; setup_logging("INFO", str(log_file))
before = datetime.now(timezone.utc); logging.getLogger("ts_probe").info("hello"); after = datetime.now(timezone.utc)
for h in root_logger.handlers: h.close()      # fixture teardown removes them
record = json.loads(log_file.read_text(encoding="utf-8"))   # INFO level -> exactly one line
assert key list, offset, and bounds (see DATA)
```

**DATA (assertions):**

```python
assert list(record) == [
    "asctime", "levelname", "name", "message", "module", "funcName", "lineno", "timestamp",
]
ts = datetime.fromisoformat(record["timestamp"])
assert ts.utcoffset() == timedelta(0)
slack = timedelta(milliseconds=1)  # fromtimestamp rounds to the µs; now() floors
assert before - slack <= ts <= after + slack
```

Notes:
- Use log level `"INFO"`: `setup_logging`'s own `"Logging initialized"` line is DEBUG, so
  the file holds exactly one record.
- Don't compare the `timestamp` string exactly and don't compare it against `asctime`
  (see summary, "Known properties").

## 2. Implementation

**WHERE:** `src/mcp_coder_utils/log_utils.py`, `setup_logging`, inside `if log_file:`.

**WHAT:** no signature changes. Only the `JsonFormatter(...)` construction and the comment
above it change.

**HOW:**

```python
# JSON lines; "timestamp" is aware UTC ISO 8601 (asctime stays for existing readers).
json_formatter = JsonFormatter(
    fmt="%(asctime)s %(levelname)s %(name)s %(message)s %(module)s %(funcName)s %(lineno)d",
    timestamp=True,
)
```

This replaces the stale comment `# This formatter ensures timestamp and level are included
as separate fields in JSON`. `fmt` stays exactly as before. The console sink and the
`structlog.configure(...)` call stay untouched.

**DATA:** each file line is a JSON object with keys, in order:
`asctime, levelname, name, message, module, funcName, lineno, timestamp`. `timestamp` is
`datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()`, e.g.
`"2026-12-14T08:29:59.162000+00:00"`.

## 3. Done when

- The new test fails before the change and passes after it.
- All project checks pass.
- One commit holds the test and the implementation, e.g.
  `feat(log_utils): add UTC ISO timestamp to the JSON file sink (#96)`.
