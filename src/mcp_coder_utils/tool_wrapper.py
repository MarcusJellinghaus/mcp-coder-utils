"""Failure exception and call wrapper for MCP tool functions.

Tool functions raise `ToolFailure` for failures the caller should read; they
need no `mcp` import. The server registers each tool through `wrap_tool`,
passing its own error class (e.g. FastMCP's `ToolError`), so the `mcp` import
path stays in the server.
"""

import asyncio
import functools
import inspect
import logging
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, ParamSpec, TypeVar, cast

__all__ = ["ToolFailure", "wrap_tool"]

logger = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")


class ToolFailure(Exception):
    """Expected failure of a tool; the message is meant for the caller.

    Subclass freely: `wrap_tool` converts every subclass the same way.
    """


def _cut_message(message: str, max_chars: int | None) -> str:
    """Cut `message` to `max_chars`, ending with a truncation marker.

    Returns:
        `message` unchanged when `max_chars` is None or not exceeded, else
        a prefix plus the marker, `max_chars` long in total; a plain cut at
        `max_chars` when the marker alone would not fit.
    """
    if max_chars is None or len(message) <= max_chars:
        return message
    suffix = f" [message truncated: {len(message)} chars]"
    if len(suffix) >= max_chars:
        return message[: max(max_chars, 0)]
    return message[: max_chars - len(suffix)] + suffix


def _elapsed_ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)


@contextmanager
def _tool_call(
    name: str,
    error_class: Callable[[str], Exception],
    expected: tuple[type[Exception], ...],
    max_error_chars: int | None,
    log_traceback: bool,
) -> Iterator[None]:
    """Log one tool call and convert expected failures to `error_class`.

    `ToolFailure` and `expected` become `error_class(message)`; other
    exceptions are re-raised unchanged.

    Raises:
        asyncio.CancelledError: Re-raised when the call is cancelled.
    """
    caught: tuple[type[Exception], ...] = (ToolFailure, *expected)
    start = time.monotonic()
    try:
        yield
    except caught as exc:
        logger.warning(
            "tool %s failed in %d ms: %s",
            name,
            _elapsed_ms(start),
            type(exc).__name__,
        )
        raise error_class(_cut_message(str(exc), max_error_chars)) from exc
    except asyncio.CancelledError:
        logger.info("tool %s cancelled after %d ms", name, _elapsed_ms(start))
        raise
    except Exception as exc:
        logger.error(
            "tool %s raised %s in %d ms",
            name,
            type(exc).__name__,
            _elapsed_ms(start),
            # None, not False: logging stores the value on the record as given.
            exc_info=True if log_traceback else None,
        )
        raise
    else:
        logger.info("tool %s succeeded in %d ms", name, _elapsed_ms(start))


def wrap_tool(
    fn: Callable[P, R],
    *,
    error_class: Callable[[str], Exception],
    name: str | None = None,
    expected: tuple[type[Exception], ...] = (),
    limit_text: Callable[[str], str] | None = None,
    max_error_chars: int | None = None,
    log_traceback: bool = False,
) -> Callable[P, R]:
    """Wrap a tool function: log the call, convert failures, limit the reply.

    `ToolFailure` and the types in `expected` are logged at WARNING and
    re-raised as `error_class(message)`, chained to the original; the message
    is cut to `max_error_chars` when given, never line-capped. Any other
    exception is logged at ERROR (traceback only with `log_traceback=True`)
    and re-raised unchanged, not limited. A `str` result goes through
    `limit_text` when given; non-`str` results pass through unchanged. An
    async tool is cancelled → one INFO record, `CancelledError` re-raised.

    Log records hold the tool name (`name`, else `fn.__name__`), the outcome,
    the duration in ms and the exception's type name — never parameters,
    never the exception message.

    Argument validation errors happen before the call and are neither logged
    nor limited. FastMCP prefixes `Error executing tool <name>: `, so the
    client's text is slightly longer than `max_error_chars`. The duration
    includes anything the caller does before the wrapped function runs (e.g.
    a lock wait when applied outside one).

    The wrapper keeps `fn`'s name, docstring and signature, from which
    FastMCP builds the schema; for an async `fn` the wrapper is itself a
    coroutine function.

    Returns:
        A callable with the same signature as `fn`.
    """
    tool_name = name or fn.__name__

    def finish(result: Any) -> Any:
        if limit_text is not None and isinstance(result, str):
            return limit_text(result)
        return result

    if inspect.iscoroutinefunction(fn):
        async_fn = cast(Callable[..., Any], fn)

        @functools.wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            with _tool_call(
                tool_name, error_class, expected, max_error_chars, log_traceback
            ):
                result = finish(await async_fn(*args, **kwargs))
            return result

        return cast(Callable[P, R], async_wrapper)

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        with _tool_call(
            tool_name, error_class, expected, max_error_chars, log_traceback
        ):
            result = finish(fn(*args, **kwargs))
        return cast(R, result)

    return wrapper
