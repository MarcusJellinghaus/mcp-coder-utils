# review-implementation review log 1

## Round 1 — 2026-12-26

**Findings**:

`src/mcp_coder_utils/tool_wrapper.py:91` — low — The success record is written and the timing stops before `finish()` runs `limit_text`. If `limit_text` raises, the call is already logged as "succeeded" and the exception goes out with no log record. The logged duration also leaves out the limiting step, which on large input is the slow `bound_text`/`guard_output`. Fix: run `finish(result)` inside the `_tool_call` block in both wrappers (lines 148 and 158).
`src/mcp_coder_utils/tool_wrapper.py:43` — low — `_cut_message` breaks its own "`max_chars` long in total" promise when `max_chars` is shorter than the `" [message truncated: N chars]"` suffix (about 30 chars): it returns the whole suffix, which is longer than `max_chars`. This is from reading the code, not from running it.
`src/mcp_coder_utils/log_utils.py:488` — low — The new `ToolFailure` branch repeats the structlog and stdlib calls of the error branch below it; only the log level and `exc_info` differ. Choosing those two values once and keeping a single block removes about 20 duplicated lines (DRY).
`tests/test_text_limit.py:1` — low — No test covers the Constraint that `bound_text` must be fast on large input (for example 100,000 lines of 200 chars at 400 lines / 24,000 chars). The incremental omitted-char count can break again without any test failing.

**Decisions**:

tasks

- In src/mcp_coder_utils/tool_wrapper.py, move the `finish(result)` call (lines ~148 and ~158, both wrappers) inside the `_tool_call` block. The success record should then be written only after `limit_text` finishes, the logged duration should include the limiting step, and an exception raised by `limit_text` should be logged as a failure. Add a test where `limit_text` raises and assert that the call is not logged as succeeded.
- In src/mcp_coder_utils/tool_wrapper.py `_cut_message` (~line 43), make the result never longer than `max_chars`, even when `max_chars` is shorter than the ' [message truncated: N chars]' suffix. For example, cut the suffix itself, or return a plain hard cut at `max_chars`. Add a test with a `max_chars` smaller than the suffix and assert `len(result) <= max_chars`.
- In src/mcp_coder_utils/log_utils.py (~line 488), merge the new `ToolFailure` branch with the error branch. Choose the log level and `exc_info` once, based on whether the exception is a `ToolFailure`, and keep one structlog/stdlib logging block. Behaviour must stay the same: `ToolFailure` is logged without a traceback, and other exceptions are logged with one.
- In tests/test_text_limit.py, add a test that calls `bound_text` on large input (e.g. 100,000 lines of 200 chars, limited to 400 lines / 24,000 chars). Assert that it finishes within a generous wall-clock limit (e.g. a few seconds), so the incremental omitted-char counting can't regress to quadratic cost without a test failing.

**Changes**:

applied
applied
applied
applied
applied

## Round 2 — 2026-12-26

**Findings**:

`tests/test_text_limit.py:142` — low — The timing check `elapsed < 1.0` uses wall-clock time on shared Windows Jenkins agents under `-n auto`, so it can fail at random when the agent is busy. The test already reports about 0.1 s against over 1 s for the old cost, so a looser bound (e.g. 3–5 s) still catches the old per-line recount.

**Decisions**:

tasks

- In tests/test_text_limit.py (~line 142), loosen the large-input timing bound from `elapsed < 1.0` to a few seconds (e.g. `< 5.0`), so a busy Windows agent under `-n auto` doesn't fail the test at random. The bound must still fail for the old per-line omitted-char recount: confirm that the old algorithm takes well over the new bound on this input. If it doesn't, increase the input size until it clearly does, keeping the new code's runtime far below the bound.

**Changes**:

applied
applied

## Round 3 — 2026-12-26

**Findings**:

NO FINDINGS

**Decisions**:

dismiss

**Changes**:

dismiss
