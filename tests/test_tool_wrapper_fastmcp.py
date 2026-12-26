"""`wrap_tool` through a real FastMCP server and an in-memory client session.

The module uses string annotations, so FastMCP must resolve them through the
wrapper (`inspect.signature(fn, eval_str=True)`) to build the same schema.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.shared.memory import create_connected_server_and_client_session
from mcp.types import CallToolResult, TextContent
from pydantic import Field

from mcp_coder_utils.tool_wrapper import ToolFailure, wrap_tool


def sync_tool(
    count: Annotated[int, Field(ge=1, description="How many.")], label: str = "x"
) -> str:
    """Sync tool."""
    return f"{label}*{count}"


async def async_tool(
    count: Annotated[int, Field(ge=1, description="How many.")],
) -> str:
    """Async tool."""
    return f"async*{count}"


def failing_tool(name: str) -> str:
    """Raise ToolFailure."""
    raise ToolFailure(f"Unknown: {name}. Available: a, b")


TOOLS: list[Callable[..., Any]] = [sync_tool, async_tool, failing_tool]


def _plain_server() -> FastMCP:
    server = FastMCP("plain")
    for fn in TOOLS:
        server.add_tool(fn)
    return server


def _wrapped_server() -> FastMCP:
    server = FastMCP("wrapped")
    for fn in TOOLS:
        server.add_tool(wrap_tool(fn, error_class=ToolError))
    return server


async def _list_tools(server: FastMCP) -> list[dict[str, Any]]:
    async with create_connected_server_and_client_session(server) as session:
        tools = (await session.list_tools()).tools
    return [tool.model_dump() for tool in tools]


async def _call(name: str, arguments: dict[str, Any]) -> CallToolResult:
    async with create_connected_server_and_client_session(_wrapped_server()) as session:
        return await session.call_tool(name, arguments)


def _text(result: CallToolResult) -> str:
    content = result.content[0]
    assert isinstance(content, TextContent)
    return content.text


async def test_tool_list_identical_with_and_without_wrapper() -> None:
    plain = await _list_tools(_plain_server())
    wrapped = await _list_tools(_wrapped_server())

    assert [tool["name"] for tool in plain] == [fn.__name__ for fn in TOOLS]
    assert wrapped == plain
    sync_schema = plain[0]["inputSchema"]
    assert sync_schema["properties"]["count"]["minimum"] == 1
    assert sync_schema["properties"]["count"]["description"] == "How many."
    assert sync_schema["required"] == ["count"]


async def test_tool_failure_arrives_as_error_with_message() -> None:
    result = await _call("failing_tool", {"name": "zzz"})

    assert result.isError is True
    assert "Unknown: zzz. Available: a, b" in _text(result)


async def test_sync_tool_returns_text() -> None:
    result = await _call("sync_tool", {"count": 3, "label": "y"})

    assert result.isError is False
    assert _text(result) == "y*3"


async def test_async_tool_returns_text() -> None:
    result = await _call("async_tool", {"count": 2})

    assert result.isError is False
    assert _text(result) == "async*2"
