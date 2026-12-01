# Step 1 — Never set, always strip `PYTHONLEGACYWINDOWSFSENCODING`

## LLM prompt

> Read `pr_info/steps/summary.md` and this file (`pr_info/steps/step_1.md`).
> Implement Step 1 with TDD: first add the tests below and confirm they fail, then
> change `src/mcp_coder_utils/subprocess_runner.py` so that they pass. Keep the change
> minimal; do not rename or change signatures of any function. Run pylint,
> pytest (`extra_args: ["-n", "auto"]`), mypy and ruff via the MCP tools; all must
> pass. Run the formatter, then make exactly one commit.

## Precondition

`src/mcp_coder_utils/subprocess_runner.py` must still contain
`"PYTHONLEGACYWINDOWSFSENCODING": "utf-8"` inside `get_utf8_env()`, and
`tests/test_subprocess_runner_real.py` must contain class
`TestRealGetPythonIsolationEnv`. If either does not hold, write one line to
`pr_info/.blocked.txt` and stop.

## WHERE

- `tests/test_subprocess_runner_helpers.py`
- `tests/test_subprocess_runner_real.py`
- `src/mcp_coder_utils/subprocess_runner.py`

## Tests first

Use `monkeypatch` only. Do not use the `os.environ.clear()/update()` pattern.
Use the literal string `"PYTHONLEGACYWINDOWSFSENCODING"` in tests, not the
private constant.

### `tests/test_subprocess_runner_helpers.py`

Add `get_utf8_env` to the existing `from mcp_coder_utils.subprocess_runner import (...)`.

New class, placed before `TestPrepareEnv`:

```python
class TestGetUtf8Env:
    """Unit tests for get_utf8_env()."""

    @pytest.mark.parametrize("os_name", ["nt", "posix"])
    def test_legacy_fs_encoding_never_set(
        self, monkeypatch: pytest.MonkeyPatch, os_name: str
    ) -> None:
        """Legacy FS encoding var is stripped on every OS branch; UTF-8 keys stay."""
        monkeypatch.setenv("PYTHONLEGACYWINDOWSFSENCODING", "utf-8")
        # Patch only around the call: os.name is process-wide while patched.
        with patch("mcp_coder_utils.subprocess_runner.os.name", os_name):
            env = get_utf8_env()
        assert "PYTHONLEGACYWINDOWSFSENCODING" not in env
        assert env["PYTHONUTF8"] == "1"
        assert env["PYTHONIOENCODING"] == "utf-8"
```

New method in `TestPrepareEnv`:

```python
    @pytest.mark.parametrize(
        "command", [[sys.executable, "-c", "pass"], ["echo", "hi"]]
    )
    def test_legacy_fs_encoding_stripped_from_caller_env(
        self, command: list[str]
    ) -> None:
        """Caller env cannot re-inject the legacy FS encoding var."""
        env = prepare_env(
            command, {"PYTHONLEGACYWINDOWSFSENCODING": "utf-8"}, None
        )
        assert "PYTHONLEGACYWINDOWSFSENCODING" not in env
```

### `tests/test_subprocess_runner_real.py`

New method in `TestRealGetPythonIsolationEnv`:

```python
    def test_legacy_fs_encoding_stripped(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Inherited legacy FS encoding var must be removed."""
        monkeypatch.setenv("PYTHONLEGACYWINDOWSFSENCODING", "utf-8")
        env = get_python_isolation_env()
        assert "PYTHONLEGACYWINDOWSFSENCODING" not in env
```

Add `import pytest` if the file does not import it yet.

## WHAT (implementation)

`src/mcp_coder_utils/subprocess_runner.py`. No signature changes:

- New module-level private constant, after `MAX_STDERR_IN_ERROR`:
  `_LEGACY_FS_ENCODING_VAR = "PYTHONLEGACYWINDOWSFSENCODING"`
  The comment says that it disables UTF-8 mode on Windows and must never reach a child.
  Not added to `__all__`.
- `get_python_isolation_env() -> dict[str, str]`: add `env.pop(_LEGACY_FS_ENCODING_VAR, None)`
  next to the MCP-variable removal.
- `get_utf8_env() -> dict[str, str]`: remove the `if os.name == "nt":` block that
  sets the variable and the comment "also set legacy encoding variables".
- `prepare_env(command, env, env_remove) -> dict[str, str]`: pop the variable after
  `result.update(env)`, before the `env_remove` loop. Update the docstring.

## ALGORITHM

```
get_utf8_env:
    env = os.environ.copy()
    env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    if os.name != "nt": env["LC_ALL"] = "C.UTF-8"
    env.pop(_LEGACY_FS_ENCODING_VAR, None)   # PYTHONUTF8=1 alone gives UTF-8 fs/locale
    return env

prepare_env:
    result = isolation env if python list command else utf8 env
    if env: result.update(env)
    result.pop(_LEGACY_FS_ENCODING_VAR, None)  # caller env may re-inject it
    for key in env_remove or []: result.pop(key, None)
    return result
```

`prepare_env` docstring, middle paragraph becomes:
"Starts from os.environ, applies Python isolation or UTF-8 settings based on
command type, merges caller-provided env on top, strips
PYTHONLEGACYWINDOWSFSENCODING (it disables UTF-8 mode on Windows), then removes
any keys listed in env_remove."

## DATA

All three functions still return `dict[str, str]`. The only difference: the key
`PYTHONLEGACYWINDOWSFSENCODING` is never present.

## Checks and commit

- `run_pylint_check`, `run_pytest_check` (`extra_args: ["-n", "auto"]`),
  `run_mypy_check`, `run_ruff_check`: all pass.
- `run_format_code`, then `git_commit` with explicit `paths` (the three files above).
- Commit message: `fix(subprocess): stop setting PYTHONLEGACYWINDOWSFSENCODING (#92)`
