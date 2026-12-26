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

## Round 2 — 2026-12-26

**Findings**:

pr_info/steps/step_3.md:45 — medium — The step changes the structlog branch of `_log_call_error` (ToolFailure goes to `structlogger.warning` without `exc_info`), but no TESTS item covers it. Every planned test uses only `caplog`, so `has_structured` is False and that branch never runs. Add one test that uses the existing pattern in this file (patch `mcp_coder_utils.log_utils.structlog` and add a `FileHandler`) and asserts that `warning` is called without `exc_info` and `error` is not called.
pr_info/steps/step_4.md:16 — medium — The planned comment says `create_connected_server_and_client_session` accepts `FastMCP` from 1.21.1 on, and lines 21–23 tell the implementer to check this in `mcp==1.21.1` before committing. Only the installed `mcp` can be inspected, so a headless implementer cannot do that check and may stall or commit an unverified claim. Base the minimum only on mcp-workspace's verified reason (the pydantic `eval_type_backport` break), drop the unverified claim, and leave the check to the lowest-deps CI run.

**Decisions**:

tasks

- In pr_info/steps/step_3.md (around line 45), add a TESTS item for the structlog branch of `_log_call_error`. Follow the existing pattern in that test file: patch `mcp_coder_utils.log_utils.structlog` and add a `FileHandler` so `has_structured` is True. Raise a `ToolFailure` and assert that `structlogger.warning` is called without `exc_info` and `structlogger.error` is not called.
- In pr_info/steps/step_4.md (lines 16–23), remove the unverified claim that `create_connected_server_and_client_session` accepts `FastMCP` from 1.21.1 on. Also remove the instruction to inspect `mcp==1.21.1` before committing. Justify the minimum `mcp` version only with mcp-workspace's verified reason (the pydantic `eval_type_backport` break), and say that the lowest-deps CI run verifies the lower bound.

**Changes**:

applied
applied
applied

## Round 3 — 2026-12-26

**Findings**:

NO FINDINGS

**Decisions**:

dismiss

**Changes**:

dismiss
