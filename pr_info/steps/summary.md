# Summary — Issue #92: stop forcing mbcs filesystem encoding on Windows

## Problem

`get_utf8_env()` in `src/mcp_coder_utils/subprocess_runner.py` sets
`PYTHONLEGACYWINDOWSFSENCODING="utf-8"` on Windows. Python treats any non-empty,
non-`"0"` value as a flag: legacy mode switches the filesystem encoding to `mbcs`
and **disables UTF-8 mode**, even with `PYTHONUTF8=1` set. That's the opposite of
what was intended. Every process launched through `prepare_env()` inherits it:
`_run_subprocess`, `launch_process` and `subprocess_streaming.stream_subprocess`.

## Fix (design)

The variable is never set, and it is stripped wherever these helpers build an env:

| Location | Change | Why |
|---|---|---|
| `get_utf8_env()` | Drop the Windows branch that sets the variable; pop it unconditionally. Keep `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8` and the non-Windows `LC_ALL=C.UTF-8`. | `PYTHONUTF8=1` alone gives UTF-8 filesystem and locale encoding. The pop removes an inherited value. |
| `get_python_isolation_env()` | Pop the variable unconditionally. | Direct callers (mcp_coder re-exports it) must get a clean env. |
| `prepare_env()` | Pop the variable after the caller `env` is merged, before `env_remove`. | Callers passing `os.environ.copy()` (mcp-tools-py mypy runner) would otherwise put it back. |

Design properties:

- **No OS branch for the strip.** The variable does nothing outside Windows, and the tests run the same way on Linux CI.
- **Exact-key removal.** This is the same limit as `env_remove`.
- **Public API unchanged.** Names, signatures and `__all__` stay the same.
- **One private constant** `_LEGACY_FS_ENCODING_VAR = "PYTHONLEGACYWINDOWSFSENCODING"` used by all three pops.
- Callers can no longer set the variable on purpose. This is intended, because no legitimate use exists.

No new modules and no new dependencies. Architecture rules (leaf library, mechanism only) are unaffected.

## Files modified

| File | Change |
|---|---|
| `src/mcp_coder_utils/subprocess_runner.py` | Constant; pops in `get_python_isolation_env`, `get_utf8_env`, `prepare_env`; drop Windows branch in `get_utf8_env`; update comment and `prepare_env` docstring. |
| `tests/test_subprocess_runner_helpers.py` | New `TestGetUtf8Env` (1 test parametrized over `os.name`); 1 new test in `TestPrepareEnv` (parametrized over Python and non-Python commands). |
| `tests/test_subprocess_runner_real.py` | 1 new test in `TestRealGetPythonIsolationEnv`. |

No files created apart from these plan files.

## Steps

1. `step_1.md`: tests and the fix in `subprocess_runner.py` (one commit).
