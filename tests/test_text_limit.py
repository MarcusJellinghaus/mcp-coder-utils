"""Tests for `bound_text`."""

import time

import pytest

from mcp_coder_utils.text_limit import bound_text

MAX_LINES = 300
MAX_CHARS = 16_000
LINE_CHARS = 500


def _fence_count(lines: list[str]) -> int:
    return sum(1 for line in lines if line.lstrip().startswith("```"))


def test_short_text_is_unchanged() -> None:
    """Text within budget comes back as it went in."""
    text = "line one\nline two\n"
    assert bound_text(text, MAX_LINES, MAX_CHARS, line_chars=LINE_CHARS) == text


def test_long_line_gets_truncation_marker() -> None:
    """A line over line_chars is cut and names its original length."""
    result = bound_text("x" * 2000, MAX_LINES, MAX_CHARS, line_chars=LINE_CHARS)
    assert result == "x" * LINE_CHARS + " [line truncated: 2000 chars]"


def test_many_lines_keep_head_tail_marker_and_hint() -> None:
    """1000 lines: bounded, first and last kept, omitted count right, hint last."""
    lines = [f"line {i}" for i in range(1000)]
    result = bound_text(
        "\n".join(lines), 50, MAX_CHARS, line_chars=LINE_CHARS, hint="narrow it"
    )
    out = result.splitlines()
    assert len(out) <= 50
    assert out[0] == "line 0"
    assert out[-2] == "line 999"
    assert out[-1] == "narrow it"
    kept = [line for line in out if line.startswith("line ")]
    omitted = 1000 - len(kept)
    omitted_chars = sum(len(line) for line in lines if line not in kept)
    assert f"[... {omitted} lines / {omitted_chars} chars omitted ...]" in out


def test_char_heavy_text_stays_within_max_chars() -> None:
    """Few long lines over the char budget are cut to max_chars."""
    text = "\n".join("y" * 400 for _ in range(100))
    result = bound_text(text, 300, 5000, line_chars=LINE_CHARS, hint="hint")
    assert len(result) <= 5000
    assert result.endswith("hint")
    assert "omitted ..." in result


def test_keep_tail_keeps_no_head_lines() -> None:
    """keep='tail' starts with the marker, then tail lines."""
    lines = [f"line {i}" for i in range(1000)]
    result = bound_text(
        "\n".join(lines), 20, MAX_CHARS, line_chars=LINE_CHARS, keep="tail"
    )
    out = result.splitlines()
    assert out[0].startswith("[... ")
    assert "line 0" not in out
    assert out[-1] == "line 999"


def test_cut_inside_fence_balances_each_part() -> None:
    """A cut inside a fenced block leaves an even number of fences per part."""
    lines = ["```"] + [f"code {i}" for i in range(500)] + ["```"]
    out = bound_text(
        "\n".join(lines), 30, MAX_CHARS, line_chars=LINE_CHARS
    ).splitlines()
    marker_idx = next(i for i, line in enumerate(out) if line.startswith("[... "))
    assert _fence_count(out[:marker_idx]) % 2 == 0
    assert _fence_count(out[marker_idx + 1 :]) % 2 == 0


def test_fenced_char_heavy_block_respects_both_limits() -> None:
    """Fences included, the result stays within max_lines and max_chars."""
    lines = ["```"] + ["z" * 300 for _ in range(1000)] + ["```"]
    result = bound_text("\n".join(lines), 20, 2000, line_chars=LINE_CHARS, hint="h")
    assert len(result.splitlines()) <= 20
    assert len(result) <= 2000
    out = result.splitlines()
    marker_idx = next(i for i, line in enumerate(out) if line.startswith("[... "))
    assert _fence_count(out[:marker_idx]) % 2 == 0
    assert _fence_count(out[marker_idx + 1 :]) % 2 == 0


@pytest.mark.parametrize("max_lines", [1, 2, 3, 4])
@pytest.mark.parametrize("hint", [None, "the hint"])
def test_tiny_max_lines_gives_marker_only(max_lines: int, hint: str | None) -> None:
    """No room for head or tail: only the marker (and the hint) remain."""
    text = "\n".join(f"line {i}" for i in range(100))
    out = bound_text(
        text, max_lines, MAX_CHARS, line_chars=LINE_CHARS, hint=hint
    ).splitlines()
    assert out[0].startswith("[... 100 lines / ")
    assert out[1:] == ([hint] if hint else [])


def test_shortened_line_only_adds_hint() -> None:
    """Only a line was shortened: the capped line, then the hint."""
    result = bound_text(
        "x" * 2000, MAX_LINES, MAX_CHARS, line_chars=LINE_CHARS, hint="narrow it"
    )
    assert result == "x" * LINE_CHARS + " [line truncated: 2000 chars]\nnarrow it"


def test_shortened_line_only_without_hint() -> None:
    """Only a line was shortened and no hint: the capped line alone."""
    result = bound_text("a\n" + "x" * 2000, MAX_LINES, MAX_CHARS, line_chars=10)
    assert result == "a\n" + "x" * 10 + " [line truncated: 2000 chars]"


def test_line_chars_is_honoured() -> None:
    """line_chars=10 caps a 50-char line at 10 chars."""
    result = bound_text("y" * 50, MAX_LINES, MAX_CHARS, line_chars=10)
    assert result == "y" * 10 + " [line truncated: 50 chars]"


def test_shortened_line_with_hint_over_max_lines_stays_within() -> None:
    """Capped lines fit, the hint would not: still within max_lines, hint last."""
    text = "\n".join(["short"] * 5 + ["x" * 2000])
    result = bound_text(text, 6, MAX_CHARS, line_chars=LINE_CHARS, hint="narrow it")
    out = result.splitlines()
    assert len(out) <= 6
    assert out[-1] == "narrow it"


def test_large_input_is_fast() -> None:
    """200,000 lines of 200 chars: omitted chars are not recounted per dropped line."""
    text = "\n".join("w" * 200 for _ in range(200_000))

    start = time.perf_counter()
    result = bound_text(text, 1_000, 24_000, line_chars=LINE_CHARS, hint="h")
    elapsed = time.perf_counter() - start

    assert len(result) <= 24_000
    # About 0.15 s; recounting the omitted lines per dropped line took about
    # 13 s. The loose bound tolerates a busy agent and still catches that.
    assert elapsed < 5.0
