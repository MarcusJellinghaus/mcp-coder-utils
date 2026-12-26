# review-plan review log 1

## Round 1 — 2026-12-26

**Findings**:

pr_info/steps/step_4.md:12 — medium — `mcp` goes into the `test` extra with no version bounds. The test imports `mcp.server.fastmcp` and `mcp.server.fastmcp.exceptions.ToolError`, and the issue says that import path changes in `mcp` v2. That is a known break, so pin it as `mcp>=<first version whose create_connected_server_and_client_session accepts FastMCP>,<2` and add a one-line comment, following the version rules in `pyproject.toml`.
pr_info/steps/step_2.md:112 — medium — The one-line error-list test runs with `max_error_chars` unset, so nothing can be cut and the test proves nothing. It cannot catch a line cap applied to error messages, which is what the issue's test "a one-line error list above the old line cap arrives complete" is about. Also run it with `max_error_chars` set above the message length (e.g. 5,000) and assert the 2,000-char message arrives complete.

**Decisions**:

tasks

- In pr_info/steps/step_4.md:12, give the `mcp` dependency in the `test` extra version bounds: `mcp>=<first version whose create_connected_server_and_client_session accepts FastMCP>,<2`, with a one-line comment saying the upper bound is there because the `mcp.server.fastmcp` / `mcp.server.fastmcp.exceptions.ToolError` import path changes in v2. Follow the version rules in `pyproject.toml`.
- In pr_info/steps/step_2.md:112, change the one-line error-list test to also run with `max_error_chars` set above the message length (e.g. 5,000), and assert that the 2,000-char message arrives complete. That way the test catches a line cap being applied to error messages.

**Changes**:

applied
applied — minimum 1.21.1 taken from mcp-workspace's pin, not confirmed as the first version whose create_connected_server_and_client_session accepts FastMCP; the step tells the implementer to check it in 1.21.1 and raise the minimum if needed
applied
