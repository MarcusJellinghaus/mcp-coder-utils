"""Bound text to a line count, a character count and a per-line length.

`bound_text` keeps the head and tail of an over-long text, replaces the middle
with a counted marker and balances code fences left open at the cut. The caller
chooses all limits. Input must be a `str`; other types are not handled, so
callers check before calling.
"""

from itertools import accumulate
from typing import Literal

__all__ = ["bound_text"]

_FENCE = "```"


def _cap_line(line: str, line_chars: int) -> str:
    if len(line) <= line_chars:
        return line
    return line[:line_chars] + f" [line truncated: {len(line)} chars]"


def _odd_fences(lines: list[str]) -> bool:
    return sum(1 for line in lines if line.lstrip().startswith(_FENCE)) % 2 == 1


def _fenced(head: list[str], tail: list[str]) -> tuple[list[str], list[str]]:
    """Close a fence left open at the end of head; reopen one in tail.

    Returns:
        The head and tail with their fences balanced.
    """
    out_head = head + [_FENCE] if _odd_fences(head) else head
    out_tail = [_FENCE] + tail if _odd_fences(tail) else tail
    return out_head, out_tail


def bound_text(
    text: str,
    max_lines: int,
    max_chars: int,
    *,
    line_chars: int,
    hint: str | None = None,
    keep: Literal["both", "tail"] = "both",
) -> str:
    """Bound `text` to `max_lines` lines and `max_chars` chars.

    Each line is capped at `line_chars`. Over budget, the head and tail are
    kept (only the tail with keep="tail"), the middle becomes a counted
    marker, a code fence left open at the cut is balanced, and `hint` ends
    the text. The hint is added whenever anything was cut, also when only a
    line was shortened.

    Returns:
        The bounded text; `text` itself when within budget and no line was
        shortened.
    """
    original = text.splitlines()
    lines = [_cap_line(line, line_chars) for line in original]
    hint_lines = [hint] if hint else []
    if len(lines) <= max_lines and len("\n".join(lines)) <= max_chars:
        if lines == original:
            return text
        shortened = "\n".join(lines + hint_lines)
        if len(lines) + len(hint_lines) <= max_lines and len(shortened) <= max_chars:
            return shortened

    total = len(original)
    prefix = list(accumulate((len(line) for line in original), initial=0))

    def marker(head_n: int, tail_n: int) -> str:
        omitted_chars = prefix[total - tail_n] - prefix[head_n]
        return (
            f"[... {total - head_n - tail_n} lines / {omitted_chars} chars omitted ...]"
        )

    room = max_lines - 2 - 2
    if room < 1:
        return "\n".join([marker(0, 0)] + hint_lines)[:max_chars]

    room = min(room, len(lines))
    head_n = 0 if keep == "tail" else room * 2 // 3
    tail_n = room - head_n
    head, tail = lines[:head_n], lines[len(lines) - tail_n :]

    def render() -> str:
        out_head, out_tail = _fenced(head, tail)
        mid = [marker(len(head), len(tail))]
        return "\n".join(out_head + mid + out_tail + hint_lines)

    result = render()
    while len(result) > max_chars and (head or tail):
        if len(head) > len(tail):
            head.pop()
        else:
            tail.pop(0)
        result = render()
    return result[:max_chars]
