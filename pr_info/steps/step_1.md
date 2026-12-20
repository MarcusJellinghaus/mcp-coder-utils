# Step 1 — `check_toolkit` with tests, tach declaration and docs

## LLM prompt

> Read `pr_info/steps/summary.md` and this file (`pr_info/steps/step_1.md`). Implement this step test-first. Write `tests/test_toolkit_contract.py` first, then `src/mcp_coder_utils/toolkit_contract.py`, then the `tach.toml` and docs edits listed below. Keep it minimal: no checks beyond the rules table in the summary, and no public symbols beyond `check_toolkit`. Run the project's checks until they pass. Commit everything as one commit.

## WHERE

- New: `src/mcp_coder_utils/toolkit_contract.py`
- New: `tests/test_toolkit_contract.py`
- Edit: `tach.toml`, `docs/architecture/enforcement.md`, `docs/architecture/architecture.md`, `README.md`, `docs/toolkit-interface.md`, and `vulture_whitelist.py` only if vulture flags something.

## WHAT

```python
# src/mcp_coder_utils/toolkit_contract.py
"""Contract test for toolkits: check a toolkit against a sample project."""

__all__ = ["check_toolkit"]

_RAISED = object()  # sentinel: the called method raised

def check_toolkit(
    toolkit: Toolkit, project_dir: Path, *, failing_request: str = "test@quick"
) -> list[str]: ...

def _call(label: str, fn: Callable[[], object], problems: list[str]) -> object:
    """Call fn; on exception append f"{label} raised: {type}: {msg}" and return _RAISED."""

def _check_info(info: object, problems: list[str]) -> dict[str, list[str]]:
    """Append describe problems; return only the well-formed actions."""
```

The docstrings must follow Google style with a `Returns:` section, as for the rest of `src/`. The `check_toolkit` docstring states that runs write into `project_dir`, so callers pass a throwaway copy.

## HOW

- Imports: `dataclasses`, `functools.partial`, `typing.get_args`, `collections.abc.Callable`, `pathlib.Path`. From `mcp_coder_utils.toolkit`: `ActionRequest`, `ActionResult`, `Finding`, `Toolkit`, `ToolkitInfo`. From `mcp_coder_utils.tool_verify`: `VerifyItem`, `VerifyStatus`. **No pytest import.**
- Use `functools.partial` rather than lambdas inside loops (ruff B023).
- The broad `except Exception` in `_call` and around `dataclasses.replace` is intentional (pylint W0718 is already disabled project-wide).
- `toolkit.py` is not touched and must not import `toolkit_contract`.

## ALGORITHM

```
problems = []; action, _, depth = failing_request.partition("@")
info = _call("describe", toolkit.describe, problems)
actions = {} if info is _RAISED else _check_info(info, problems)
if depth not in actions.get(action, []): problems += f"run {failing_request}: not declared"
else: for n in 1, 2: result = _call(f"run {req}", partial(toolkit.run, request), problems)
      -> not ActionResult / status != "findings" / no findings -> "run {req}: run {n} ..."
      -> else: for i, f in enumerate(findings):
                 f not a Finding -> "run {req}: findings[{i}] is not a Finding"; skip this item
                 f.key not a str -> "keys: ..."; skip this item
                 empty key -> "keys: ..."; else add the key to this run's key set
               fix_text not a str -> "fix_text: ..."; elif blank (strip) -> "fix_text: ..."
               any item skipped -> drop this run's key set (no key-set comparison)
      both key sets collected and unequal -> "keys: runs differ — only in run 1: [...]; only in run 2: [...]"
for target in [None, *actions]: items = _call(f"verify({target})", partial(toolkit.verify, project_dir, target), problems)
      -> not a list, or an item that is not a VerifyItem / has an empty name / has a status not in get_args(VerifyStatus) -> "verify({target}): ..."
fragments = _call("prompt_fragments", toolkit.prompt_fragments, problems) -> not a dict with str keys and values -> "prompt_fragments: ..."
return problems
```

`_check_info(info, problems)`:

```
not ToolkitInfo -> "describe: returned <type>, expected ToolkitInfo"; return {}
actions not a non-empty dict -> "describe: actions must be a non-empty dict"; valid = {}   (no early return)
else valid = {name: depths for well-formed entries (str name, non-empty list of str)}; each other entry -> "describe: action ..."
try dataclasses.replace(info) except Exception -> "describe: invalid params_schema: <msg>"   (always runs)
llm_permissions not a dict -> "describe: llm_permissions must be a dict"
else for each action, per_action:
    per_action not a dict -> "describe: llm_permissions[<action>] must be a dict"; do not walk into it
    else for each depth, grants: grants not a list of str -> "describe: llm_permissions ..."
         if valid: undeclared action or depth (against valid) -> "describe: llm_permissions ..."
return valid
```

A bad `actions` value does not stop the `params_schema` check or the `llm_permissions` shape checks. Only the "undeclared action or depth" check needs declared actions, so it is skipped when `valid` is empty; that is intended. `_check_info` never raises on a malformed `ToolkitInfo`, so `check_toolkit` always returns `list[str]`.

The request is `ActionRequest(action=action, depth=depth, project_dir=project_dir, params={})`.

## DATA

- Returns `list[str]`, in check order. `[]` means the toolkit conforms.
- Problem prefixes: `describe` (`describe:` / `describe raised:`), `run <request>` (`run test@quick:` / `run test@quick raised:`), `keys:`, `fix_text:`, `verify(<action>)` (`verify(None):`, `verify(check) raised:`), `prompt_fragments` (`prompt_fragments:` / `prompt_fragments raised:`).

## Tests — `tests/test_toolkit_contract.py` (write first)

- `SCHEMA = {"type": "object", "properties": {}, "additionalProperties": False}`
- `_result(*keys: str, fix_text: str = "Fix the failing test.") -> ActionResult`: status `findings`, one `Finding(key=k, message="m")` per key.
- `_Fake(Toolkit)`, the conforming toolkit:
  - `describe`: actions `{"test": ["quick"], "check": ["quick"]}`, `llm_permissions={"test": {"quick": ["Bash(pytest)"]}}`
  - `run`: `_result("t::a")`
  - `verify`: `[VerifyItem("a", "ok"), VerifyItem("b", "warning"), VerifyItem("c", "error")]`. Warning and error items must not count as problems.
  - `prompt_fragments`: `{"fix.test": "Fix."}`
- `test_conforming_toolkit(tmp_path)`: `check_toolkit(_Fake(), tmp_path) == []`.
- `test_undeclared_failing_request(tmp_path)`: `check_toolkit(_Fake(), tmp_path, failing_request="test@full") == ["run test@full: not declared"]`. This shows that the parameter is used.
- `test_broken_rule_is_named(tmp_path, monkeypatch, method, replacement, prefix)` does `monkeypatch.setattr(fake, method, replacement)`, then asserts `any(p.startswith(prefix) for p in problems)`. One row per rule:

| id | method | replacement | prefix |
|----|--------|-------------|--------|
| describe_raises | describe | raises `RuntimeError` | `describe raised` |
| describe_wrong_type | describe | returns `"info"` | `describe:` |
| actions_empty | describe | `ToolkitInfo(actions={}, …)` | `describe:` |
| depths_empty | describe | actions `{"test": []}` | `describe:` |
| schema_invalid | describe | valid info, then `info.params_schema = {"type": 5}` | `describe:` |
| perms_undeclared | describe | `llm_permissions={"lint": {"quick": []}}` | `describe:` |
| perms_not_str | describe | `llm_permissions={"test": {"quick": [1]}}` | `describe:` |
| perms_not_dict | describe | `llm_permissions={"test": ["x"]}` | `describe:` |
| run_raises | run | raises | `run test@quick raised` |
| run_wrong_type | run | returns `"x"` | `run test@quick:` |
| run_status_ok | run | `ActionResult(status="ok", summary="s")` | `run test@quick:` |
| run_findings_emptied | run | `_result("a")` with `.findings = []` set after construction (status/findings mismatch) | `run test@quick:` |
| key_empty | run | `_result("")` | `keys:` |
| keys_differ | run | returns `_result("a")`, then `_result("b")` | `keys:` |
| fix_text_empty | run | `_result("a", fix_text=" ")` | `fix_text:` |
| finding_wrong_type | run | `_result("a")` with `.findings = ["x"]` set after construction | `run test@quick: findings[0] is not a Finding` |
| key_not_str | run | `_result("a")` with `.findings = [Finding(key=1, message="m")]` (`# type: ignore[arg-type]`) | `keys:` |
| fix_text_not_str | run | `_result("a")` with `.fix_text = None` set after construction | `fix_text:` |
| verify_raises_for_action | verify | raises only when `action == "check"` | `verify(check) raised` |
| verify_wrong_type | verify | returns `"x"` | `verify(None):` |
| verify_item_no_name | verify | `[VerifyItem("", "ok")]` | `verify(None):` |
| verify_item_bad_status | verify | item whose `status` is set to `"bogus"` after construction | `verify(None):` |
| prompt_raises | prompt_fragments | raises | `prompt_fragments raised` |
| prompt_wrong_type | prompt_fragments | returns `{"a": 1}` | `prompt_fragments:` |

Build each replacement in a small zero-argument factory (`Callable[[], Callable[..., object]]`), and call it inside the test, so stateful fakes such as `keys_differ` are fresh for every run.

## Wiring and docs

- `tach.toml`:
  - Add a module entry:
    ```toml
    [[modules]]
    path = "mcp_coder_utils.toolkit_contract"
    # Contract test for toolkits (check_toolkit). No pytest import.
    depends_on = [
        { path = "mcp_coder_utils.toolkit" },
        { path = "mcp_coder_utils.tool_verify" },
    ]
    ```
  - Add `toolkit_contract -> toolkit, tool_verify` to the header comment's list.
- `docs/architecture/enforcement.md`, "Independence between modules": add `toolkit_contract` -> `toolkit`, `tool_verify`.
- `docs/architecture/architecture.md`, package layout: add `toolkit_contract.py` after `toolkit.py`.
- `README.md`, module table, after the `toolkit` row: `| `toolkit_contract` | Check a toolkit against the toolkit contract on a sample project (`check_toolkit`); see [Toolkit interface](#toolkit-interface). |`
- `docs/toolkit-interface.md`:
  - New section `## Contract test` before `## Versioning`:
    - the signature and the import (`from mcp_coder_utils.toolkit_contract import check_toolkit`)
    - the rules table from the summary, which is also the problem-prefix list
    - an example that builds a sample with one passing and one failing test in `tmp_path`, then `assert check_toolkit(PythonToolkit(), tmp_path) == []`
    - pass a throwaway copy, because runs write into `project_dir`. A failing sample test checked into an adopter's `tests/` would be collected by its own suite.
    - `CommandToolkit` needs its config section: `CommandToolkit(<section>)`
    - not checked: passing tests, every declared `action@depth`, line numbers in keys
  - §Versioning: replace "toolkits pin `mcp-coder-utils`" with the fact that toolkits depend on unpinned `mcp-coder-utils` installed from GitHub HEAD, so a contract-breaking change needs a major release here and coordinated changes in the toolkit repos.
