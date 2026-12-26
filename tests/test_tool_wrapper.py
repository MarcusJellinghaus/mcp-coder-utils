"""Tests for tool_wrapper: ToolFailure and wrap_tool."""

import asyncio
import contextlib
import inspect
import logging
from collections.abc import Callable
from typing import Any

import pytest

from mcp_coder_utils.tool_wrapper import ToolFailure, wrap_tool

LOGGER_NAME = "mcp_coder_utils.tool_wrapper"
KINDS = ["sync", "async"]


class FakeToolError(Exception):
    """Stands in for the server's error class (e.g. FastMCP's ToolError)."""


class LookupFailure(ToolFailure):
    """A ToolFailure subclass, as a server may define."""


def _make_tool(kind: str, body: Callable[[str], Any]) -> Callable[..., Any]:
    if kind == "sync":

        def sync_tool(value: str = "v") -> Any:
            """Run the body."""
            return body(value)

        return sync_tool

    async def async_tool(value: str = "v") -> Any:
        """Run the body."""
        return body(value)

    return async_tool


def _raising(exc: BaseException) -> Callable[[str], Any]:
    def body(_value: str) -> Any:
        raise exc

    return body


def _returning(result: Any) -> Callable[[str], Any]:
    return lambda _value: result


async def _invoke(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    result = fn(*args, **kwargs)
    if inspect.isawaitable(result):
        result = await result
    return result


def _records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == LOGGER_NAME]


@pytest.fixture(autouse=True)
def _capture_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)


@pytest.mark.parametrize("kind", KINDS)
async def test_success_returns_result_and_logs_info(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    tool = wrap_tool(_make_tool(kind, _returning("ok")), error_class=FakeToolError)

    assert await _invoke(tool) == "ok"

    records = _records(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.INFO
    assert f"{kind}_tool" in records[0].getMessage()
    assert "succeeded" in records[0].getMessage()


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (ToolFailure("no such table"), ()),
        (LookupFailure("no such table"), ()),
        (FileNotFoundError("no such table"), (FileNotFoundError,)),
    ],
    ids=["ToolFailure", "subclass", "expected-type"],
)
async def test_expected_failure_is_converted(
    kind: str,
    exc: Exception,
    expected: tuple[type[Exception], ...],
    caplog: pytest.LogCaptureFixture,
) -> None:
    tool = wrap_tool(
        _make_tool(kind, _raising(exc)),
        error_class=FakeToolError,
        expected=expected,
    )

    with pytest.raises(FakeToolError) as info:
        await _invoke(tool)

    assert str(info.value) == "no such table"
    assert info.value.__cause__ is exc
    records = _records(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert type(exc).__name__ in records[0].getMessage()


@pytest.mark.parametrize("kind", KINDS)
async def test_unexpected_exception_reraised_unchanged(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    exc = RuntimeError("boom")
    tool = wrap_tool(_make_tool(kind, _raising(exc)), error_class=FakeToolError)

    with pytest.raises(RuntimeError) as info:
        await _invoke(tool)

    assert info.value is exc
    records = _records(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.ERROR
    assert "RuntimeError" in records[0].getMessage()
    assert records[0].exc_info is None


@pytest.mark.parametrize("kind", KINDS)
async def test_unexpected_exception_with_traceback(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    tool = wrap_tool(
        _make_tool(kind, _raising(RuntimeError("boom"))),
        error_class=FakeToolError,
        log_traceback=True,
    )

    with pytest.raises(RuntimeError):
        await _invoke(tool)

    records = _records(caplog)
    assert len(records) == 1
    exc_info = records[0].exc_info
    assert isinstance(exc_info, tuple)
    assert exc_info[0] is RuntimeError


@pytest.mark.parametrize("kind", KINDS)
async def test_unexpected_exception_not_limited(kind: str) -> None:
    message = "x" * 1_000
    tool = wrap_tool(
        _make_tool(kind, _raising(RuntimeError(message))),
        error_class=FakeToolError,
        max_error_chars=50,
    )

    with pytest.raises(RuntimeError) as info:
        await _invoke(tool)

    assert str(info.value) == message


@pytest.mark.parametrize("kind", KINDS)
async def test_limit_text_applied_to_str_result(kind: str) -> None:
    tool = wrap_tool(
        _make_tool(kind, _returning("y" * 100)),
        error_class=FakeToolError,
        limit_text=lambda text: text[:10] + " [cut]",
    )

    assert await _invoke(tool) == "y" * 10 + " [cut]"


@pytest.mark.parametrize("kind", KINDS)
async def test_error_message_cut_to_max_error_chars(kind: str) -> None:
    message = "z" * 1_000
    tool = wrap_tool(
        _make_tool(kind, _raising(ToolFailure(message))),
        error_class=FakeToolError,
        max_error_chars=100,
    )

    with pytest.raises(FakeToolError) as info:
        await _invoke(tool)

    text = str(info.value)
    assert len(text) == 100
    assert text.endswith(" [message truncated: 1000 chars]")
    assert text.startswith("z")


@pytest.mark.parametrize("kind", KINDS)
async def test_error_message_shorter_limit_than_marker(kind: str) -> None:
    tool = wrap_tool(
        _make_tool(kind, _raising(ToolFailure("z" * 1_000))),
        error_class=FakeToolError,
        max_error_chars=10,
    )

    with pytest.raises(FakeToolError) as info:
        await _invoke(tool)

    assert len(str(info.value)) <= 10


@pytest.mark.parametrize("kind", KINDS)
async def test_limit_text_failure_is_logged_not_succeeded(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    def broken_limit(_text: str) -> str:
        raise RuntimeError("limit broke")

    tool = wrap_tool(
        _make_tool(kind, _returning("ok")),
        error_class=FakeToolError,
        limit_text=broken_limit,
    )

    with pytest.raises(RuntimeError):
        await _invoke(tool)

    records = _records(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.ERROR
    assert "succeeded" not in records[0].getMessage()


@pytest.mark.parametrize("kind", KINDS)
async def test_limits_off_leave_text_and_message_unchanged(kind: str) -> None:
    long_text = "t" * 100_000
    text_tool = wrap_tool(
        _make_tool(kind, _returning(long_text)), error_class=FakeToolError
    )
    assert await _invoke(text_tool) == long_text

    long_message = "m" * 100_000
    fail_tool = wrap_tool(
        _make_tool(kind, _raising(ToolFailure(long_message))),
        error_class=FakeToolError,
    )
    with pytest.raises(FakeToolError) as info:
        await _invoke(fail_tool)
    assert str(info.value) == long_message


@pytest.mark.parametrize("kind", KINDS)
async def test_non_text_result_passes_through(kind: str) -> None:
    result = {"rows": [1, 2, 3]}
    tool = wrap_tool(
        _make_tool(kind, _returning(result)),
        error_class=FakeToolError,
        limit_text=lambda text: "",
    )

    assert await _invoke(tool) is result


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("max_error_chars", [None, 5_000])
async def test_one_line_error_list_arrives_complete(
    kind: str, max_error_chars: int | None
) -> None:
    names = ", ".join(f"name_{i:04d}" for i in range(200))
    message = ("Available: " + names)[:2_000]
    assert len(message) == 2_000
    assert "\n" not in message
    tool = wrap_tool(
        _make_tool(kind, _raising(ToolFailure(message))),
        error_class=FakeToolError,
        max_error_chars=max_error_chars,
    )

    with pytest.raises(FakeToolError) as info:
        await _invoke(tool)

    assert str(info.value) == message


async def test_async_cancelled_is_logged_and_reraised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    event = asyncio.Event()

    async def waiting_tool() -> str:
        await event.wait()
        return "never"

    tool = wrap_tool(waiting_tool, error_class=FakeToolError)
    task = asyncio.create_task(tool())
    await asyncio.sleep(0)
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    records = _records(caplog)
    assert len(records) == 1
    assert "cancelled" in records[0].getMessage()


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(
    "body",
    [
        _returning("ok"),
        _raising(ToolFailure("secret-message")),
        _raising(RuntimeError("secret-message")),
    ],
    ids=["success", "ToolFailure", "unexpected"],
)
async def test_log_privacy(
    kind: str, body: Callable[[str], Any], caplog: pytest.LogCaptureFixture
) -> None:
    tool = wrap_tool(_make_tool(kind, body), error_class=FakeToolError)

    with contextlib.suppress(FakeToolError, RuntimeError):
        await _invoke(tool, value="secret-param-value")

    records = _records(caplog)
    assert len(records) == 1
    for record in records:
        text = record.getMessage()
        assert "secret-param-value" not in text
        assert "secret-message" not in text
        assert record.exc_info is None


@pytest.mark.parametrize("kind", KINDS)
async def test_name_overrides_function_name(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    tool = wrap_tool(
        _make_tool(kind, _returning("ok")),
        error_class=FakeToolError,
        name="query_x",
    )

    await _invoke(tool)

    text = _records(caplog)[0].getMessage()
    assert "query_x" in text
    assert f"{kind}_tool" not in text


@pytest.mark.parametrize("kind", KINDS)
def test_metadata_preserved(kind: str) -> None:
    original = _make_tool(kind, _returning("ok"))
    tool = wrap_tool(original, error_class=FakeToolError)

    assert tool.__name__ == original.__name__
    assert tool.__doc__ == original.__doc__
    assert inspect.signature(tool) == inspect.signature(original)
    assert inspect.iscoroutinefunction(tool) is inspect.iscoroutinefunction(original)
    assert inspect.iscoroutinefunction(tool) is (kind == "async")
