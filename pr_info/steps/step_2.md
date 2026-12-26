# Step 2 — `tool_wrapper`: `ToolFailure` and `wrap_tool`

## LLM prompt

Read `pr_info/steps/summary.md`, then implement this step (`pr_info/steps/step_2.md`).
Write the tests first, then the code. The module must not import `mcp` (the
`no_agent_frameworks` contract in `.importlinter`). One commit.

## WHERE

- New: `src/mcp_coder_utils/tool_wrapper.py`
- New: `tests/test_tool_wrapper.py`
- Modified: `tach.toml` — add a module entry:
  ```toml
  [[modules]]
  path = "mcp_coder_utils.tool_wrapper"
  # ToolFailure and wrap_tool for MCP servers; no mcp import, the server passes
  # its error class. Stdlib only.
  depends_on = []
  ```

## WHAT

```python
__all__ = ["ToolFailure", "wrap_tool"]

logger = logging.getLogger(__name__)
P = ParamSpec("P"); R = TypeVar("R")

class ToolFailure(Exception):
    """Expected failure of a tool; the message is meant for the caller. Subclass freely."""

def wrap_tool(
    fn: Callable[P, R],
    *,
    error_class: Callable[[str], Exception],
    name: str | None = None,
    expected: tuple[type[Exception], ...] = (),
    limit_text: Callable[[str], str] | None = None,
    max_error_chars: int | None = None,
    log_traceback: bool = False,
) -> Callable[P, R]: ...

@contextmanager
def _tool_call(name: str, error_class, expected, max_error_chars, log_traceback) -> Iterator[None]: ...

def _cut_message(message: str, max_chars: int | None) -> str: ...
```

The `wrap_tool` docstring states: non-`str` results pass through unchanged; argument
validation errors happen before the call and are neither logged nor limited; FastMCP
prefixes `Error executing tool <name>: `, so the client's text is slightly longer than
`max_error_chars`; the duration includes anything the caller does before the wrapped
function runs (e.g. a lock wait when applied outside one).

## HOW

- `functools.wraps(fn)` on both wrappers (keeps `__name__`, `__doc__`, `__wrapped__`,
  annotations; FastMCP builds the schema from them).
- `inspect.iscoroutinefunction(fn)` chooses the `async def` wrapper; the wrapper itself
  must be a coroutine function, because FastMCP does not follow `__wrapped__` for that.
- Tool name for the log: `name or fn.__name__`.
- Stdlib only: `asyncio`, `functools`, `inspect`, `logging`, `time`, `contextlib`, `typing`.

## ALGORITHM

```
_tool_call: start = time.monotonic()
  try: yield
  except (ToolFailure, *expected) as exc: logger.warning("tool %s failed in %d ms: %s", name, ms, type(exc).__name__)
                                          raise error_class(_cut_message(str(exc), max_error_chars)) from exc
  except asyncio.CancelledError: logger.info("tool %s cancelled after %d ms", name, ms); raise
  except Exception as exc: logger.error("tool %s raised %s in %d ms", name, type(exc).__name__, ms, exc_info=log_traceback); raise
  else: logger.info("tool %s succeeded in %d ms", name, ms)
wrapper: with _tool_call(...): result = fn(*a, **kw)   # async: await fn(*a, **kw)
         return limit_text(result) if limit_text and isinstance(result, str) else result
```

`_cut_message`: `None` or within limit → unchanged; otherwise
`message[: max(max_chars - len(suffix), 0)] + suffix` with
`suffix = f" [message truncated: {len(message)} chars]"`.

`except asyncio.CancelledError` is placed before `except Exception` for clarity;
`CancelledError` is a `BaseException`, so `except Exception` would not catch it anyway.

## DATA

- `wrap_tool` returns a callable with the same signature as `fn` (`Callable[P, R]`).
- Log records: one per call, on logger `mcp_coder_utils.tool_wrapper`. INFO success,
  WARNING expected failure, ERROR unexpected exception, INFO cancelled. The message holds
  name, outcome, duration in ms and the exception's type name — never parameters, never
  the exception message.

## TESTS

`tests/test_tool_wrapper.py`. Use a small local `class FakeToolError(Exception)` as
`error_class`. Each behaviour test is parametrised over a sync and an async tool where
both apply (async tests run under `asyncio_mode = "auto"`).

- Success: result returned, one INFO record naming the tool.
- `ToolFailure`: raises `FakeToolError` with the same message, `__cause__` is the
  original, one WARNING record.
- A subclass of `ToolFailure`: same conversion.
- A type in `expected` (e.g. `FileNotFoundError`): same conversion.
- Unexpected exception (`RuntimeError`): raised unchanged (same object), one ERROR record,
  no `exc_info`; with `log_traceback=True` the record has `exc_info`.
- Unexpected exception is not limited even with `max_error_chars` set.
- Text too long: `limit_text` applied to a `str` result.
- Error message too long: message cut to `max_error_chars`, ends with the truncation marker.
- Limits off: long text and long message unchanged.
- Non-text result (e.g. a `dict`) with `limit_text` set: returned unchanged.
- A one-line error list of 2,000 chars ("Available: a, b, …") arrives complete, both
  with no `max_error_chars` and with `max_error_chars=5_000` (parametrised): the
  message is never line-capped.
- Async cancelled: a tool awaiting an event, task cancelled → `CancelledError` raised,
  one record containing "cancelled".
- Log privacy: parameter values and the exception message never appear in any record
  (`caplog`, check `record.getMessage()` and `exc_info is None` by default).
- `name="query_x"` appears in the record instead of `fn.__name__`.
- Metadata: `__name__`, `__doc__`, `inspect.signature` equal the original;
  `inspect.iscoroutinefunction` of the wrapper matches the tool.

Slow or integration tests: none.
