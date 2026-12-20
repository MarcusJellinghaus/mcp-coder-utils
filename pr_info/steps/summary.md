# Summary — #101 Toolkit contract test: `check_toolkit()` for toolkit repos

## Goal

Publish `mcp_coder_utils.toolkit_contract.check_toolkit()`. A toolkit repo (mcp-tools-py with `PythonToolkit`, mcp_coder with `CommandToolkit`) calls it from one test against a throwaway sample project. It returns the broken contract rules: an empty list means the toolkit conforms. It adds no new rule. It checks the rules of `docs/toolkit-interface.md` that mcp_coder relies on.

```python
def test_python_toolkit_meets_contract(tmp_path: Path) -> None:
    (tmp_path / "test_sample.py").write_text(SAMPLE)  # one passing, one failing test
    assert check_toolkit(PythonToolkit(), tmp_path) == []
```

## Architectural / design changes

- **New module `toolkit_contract`**, separate from `toolkit.py`, which stays the pure contract. Dependencies: `toolkit` and `tool_verify` (declared in `tach.toml`). `toolkit.py` never imports it (tach `forbid_circular_dependencies`).
- **A plain function, not a pytest base class.** pytest is only in the `test` extra. The module imports no pytest, so deptry stays clean and runtime dependencies are unchanged.
- **Language-neutral.** It only calls the contract (`describe`, `run`, `verify`, `prompt_fragments`), so a sample project in any language works.
- **Exceptions never escape.** An exception raised by the toolkit becomes the problem `"<method> raised: <Type>: <msg>"`. The return type is always `list[str]`. A caller mistake, such as a `failing_request` without `@`, is not special-cased: `partition("@")` gives an empty depth, which the "not declared" rule reports.
- **Problem strings start with a rule id**: `describe`, `run <request>`, `keys:`, `fix_text:`, `verify(<action>)`, `prompt_fragments`. This names every broken rule.

### Rules checked

| Rule id | Check |
|---------|-------|
| `describe` | Returns a `ToolkitInfo`. `actions` is a non-empty dict of `str` → non-empty list of `str`. `params_schema` is still valid: `dataclasses.replace(info)` re-runs `__post_init__` (meta-schema plus closed-object check). `llm_permissions` keys are declared actions and depths, and each value is a list of `str`. |
| `run <request>` | `failing_request` is declared. Each of two runs returns an `ActionResult` with status `findings` and at least one finding. |
| `keys:` | Every finding key is non-empty. Both runs give equal key sets (mcp_coder's rebase baseline/verification comparison depends on this). |
| `fix_text:` | Non-empty (not whitespace only) in each run. |
| `verify(<action>)` | Called with `None` and with each declared action. Returns a `list` of `VerifyItem`, each with a non-empty `name` and a valid status. Warning and error items are **not** problems. |
| `prompt_fragments` | Returns a `dict[str, str]`. No key is required. |

Deliberately not checked: passing tests in the sample (they are only there for realism), every declared `action@depth` (only `failing_request` runs, twice), line numbers in keys (known limit). `params` are always `{}` and are not validated against the schema.

## Files

| Path | Change |
|------|--------|
| `src/mcp_coder_utils/toolkit_contract.py` | **New**: `check_toolkit`, private `_call`, `_check_info`. |
| `tests/test_toolkit_contract.py` | **New**: a conforming fake gives `[]`; one parametrised broken case per rule. |
| `tach.toml` | New `[[modules]]` entry; header comment dependency list. |
| `docs/architecture/enforcement.md` | Module dependency list. |
| `docs/architecture/architecture.md` | Package layout. |
| `README.md` | Module table row. |
| `docs/toolkit-interface.md` | New "Contract test" section; fix the stale §Versioning ("toolkits pin"). |
| `vulture_whitelist.py` | Only if vulture flags `check_toolkit`. |

## Steps

1. [step_1.md](./step_1.md): `check_toolkit` with its unit tests, tach declaration and docs (one commit).
