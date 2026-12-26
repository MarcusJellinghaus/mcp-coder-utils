# Step 1 — `text_limit.bound_text`

## LLM prompt

Read `pr_info/steps/summary.md`, then implement this step (`pr_info/steps/step_1.md`).
Write the tests first, then the code. Copy `bound_text` and its helpers from the
`mcp-tools-py` reference project (`src/mcp_tools_py/utils/report_budget.py`) and its
`bound_text` tests (`tests/test_report_budget.py`); apply only the changes listed here.
One commit.

## WHERE

- New: `src/mcp_coder_utils/text_limit.py`
- New: `tests/test_text_limit.py`
- Modified: `tach.toml` — add a module entry:
  ```toml
  [[modules]]
  path = "mcp_coder_utils.text_limit"
  # Bound text to line and character limits (bound_text). Stdlib only.
  depends_on = []
  ```
  Update the header comment of `tach.toml` only in step 3 (the one new edge).

## WHAT

```python
__all__ = ["bound_text"]

_FENCE = "```"

def _cap_line(line: str, line_chars: int) -> str: ...
def _odd_fences(lines: list[str]) -> bool: ...                       # unchanged
def _fenced(head: list[str], tail: list[str]) -> tuple[list[str], list[str]]: ...  # unchanged

def bound_text(
    text: str,
    max_lines: int,
    max_chars: int,
    *,
    line_chars: int,
    hint: str | None = None,
    keep: Literal["both", "tail"] = "both",
) -> str: ...
```

Differences from the mcp-tools-py copy, nothing else:

1. `max_lines`, `max_chars` have no defaults; `line_chars` is a required keyword and
   replaces the `LINE_CHARS` constant (passed through to `_cap_line`). No module-level
   limit constants.
2. The hint is added whenever anything was cut, including when only a line was shortened.
3. Omitted characters come from prefix sums computed once, not from re-summing the
   omitted lines inside `marker()`.

Module docstring: say what it bounds, that non-`str` input is not handled (callers check),
and that the caller chooses all limits.

## HOW

Standalone module, stdlib only (`itertools.accumulate`, `typing.Literal`). No imports from
other package modules.

## ALGORITHM

```
original = text.splitlines(); lines = [_cap_line(l, line_chars) for l in original]
hint_lines = [hint] if hint else []
if len(lines) <= max_lines and len("\n".join(lines)) <= max_chars:
    if lines == original: return text
    shortened = "\n".join(lines + hint_lines)
    if len(lines) + len(hint_lines) <= max_lines and len(shortened) <= max_chars: return shortened
prefix = list(accumulate((len(l) for l in original), initial=0))
marker(h, t) = f"[... {n - h - t} lines / {prefix[n - t] - prefix[h]} chars omitted ...]"
# the rest (room, head/tail split, render(), pop loop, final [:max_chars]) is unchanged
```

## DATA

Returns `str`: `text` itself when within limits and no line was shortened; otherwise the
bounded text, ending with `hint` when given.

## TESTS

`tests/test_text_limit.py`:

- Copied from mcp-tools-py `tests/test_report_budget.py`, the `bound_text` tests only
  (not `guard_output`, `render_locations`, `render_summary`). Each call passes the
  former defaults explicitly: `max_lines=300, max_chars=16_000, line_chars=500` unless
  the test sets its own. Tests: short text unchanged; long line gets truncation marker;
  many lines keep head, tail, marker and hint; char-heavy text within `max_chars`;
  `keep="tail"`; fence balanced at the cut; fenced char-heavy block within both limits;
  tiny `max_lines` gives marker only (parametrised).
- New: only a line was shortened, `hint` given → result is the capped line, then the hint.
- New: only a line was shortened, no hint → result is the capped line only.
- New: `line_chars` is honoured (e.g. `line_chars=10` caps a 50-char line at 10).
- New: a shortened line plus the hint would exceed `max_lines` → result stays within
  `max_lines` and ends with the hint.

No permanent timing test. During implementation, measure 100,000 lines of 200 chars at
`max_lines=400, max_chars=24_000, line_chars=500` once with a scratch probe in `.scratch/`
(delete it afterwards) and note the time in the commit message.

Slow or integration tests: none.
