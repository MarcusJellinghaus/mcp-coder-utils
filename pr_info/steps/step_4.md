# Step 4 — Test through a real FastMCP

## LLM prompt

Read `pr_info/steps/summary.md`, then implement this step (`pr_info/steps/step_4.md`).
This step adds tests only, plus `mcp` as a test dependency. If a test shows that
`wrap_tool` breaks FastMCP's schema or error handling, fix `tool_wrapper.py` in this
step. One commit.

## WHERE

- Modified: `pyproject.toml` — add `mcp` to the `test` extra (today it is only
  installed indirectly through `mcp-workspace` and `mcp-tools-py`), with bounds:
  ```toml
  # Used only by tests/test_tool_wrapper_fastmcp.py; src/ must not import it.
  # >=1.21.1: create_connected_server_and_client_session accepts FastMCP, and older
  # FastMCP imports pydantic's private eval_type_backport, which current pydantic dropped.
  # <2: mcp 2.x moves mcp.server.fastmcp / mcp.server.fastmcp.exceptions.ToolError.
  "mcp>=1.21.1,<2",
  ```
  The minimum matches mcp-workspace's. Before committing, check that
  `create_connected_server_and_client_session` in `mcp==1.21.1` takes a `FastMCP`;
  if not, raise the minimum to the first version that does and fix the comment.
- New: `tests/test_tool_wrapper_fastmcp.py`

`.importlinter` stays unchanged: `no_agent_frameworks` covers `mcp_coder_utils` only, so
tests may import `mcp`.

## WHAT

Test module only. Starts with `from __future__ import annotations`, so the tools defined
in it have string annotations; this checks that FastMCP
(`inspect.signature(fn, eval_str=True)`) resolves them through the wrapper.

Local tools:

```python
def sync_tool(count: Annotated[int, Field(ge=1, description="How many.")], label: str = "x") -> str:
    """Sync tool."""
async def async_tool(count: Annotated[int, Field(ge=1, description="How many.")]) -> str:
    """Async tool."""
def failing_tool(name: str) -> str:
    """Raise ToolFailure."""   # raise ToolFailure(f"Unknown: {name}. Available: a, b")
```

## HOW

- `from mcp.server.fastmcp import FastMCP`, `from mcp.server.fastmcp.exceptions import ToolError`,
  `from mcp.shared.memory import create_connected_server_and_client_session`.
- Two servers: one registers the plain functions with `server.add_tool(fn)`, the other
  registers `wrap_tool(fn, error_class=ToolError)`.

## ALGORITHM

```
plain, wrapped = FastMCP("plain"), FastMCP("wrapped"); register the tools on each
async with create_connected_server_and_client_session(server) as session:
    tools = (await session.list_tools()).tools
compare [t.model_dump() for t in tools] of both servers
call failing_tool on wrapped → result.isError is True, message text in result.content[0].text
call sync_tool and async_tool on wrapped → isError False, expected text
```

## DATA

None (tests only).

## TESTS

`tests/test_tool_wrapper_fastmcp.py`:

- The tool list (names, descriptions, input and output schemas) is identical with and
  without the wrapper.
- A `ToolFailure` arrives with `isError: true` and its message.
- Sync and async wrapped tools return their text with `isError: false`.

Slow or integration tests: this file starts an in-memory FastMCP client session; no
network, no external service, no marker.
