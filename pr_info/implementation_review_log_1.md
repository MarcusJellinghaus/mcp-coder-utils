# review-implementation review log 1

## Round 1 — 2026-12-20

**Findings**:

tests/test_toolkit_contract.py:194 — low — No test covers `llm_permissions` with a depth that `actions` doesn't declare (e.g. `{"test": {"full": []}}`), so the "depth not declared" branch at src/mcp_coder_utils/toolkit_contract.py:230-231 is untested. The issue's rule covers both "declared actions and depths". Add a `perms_depth_undeclared` row.
tests/test_toolkit_contract.py:79 — low — No test shows that a custom `failing_request` that is declared actually runs, e.g. `failing_request="check@quick"` with a fake whose run fails, expecting problems prefixed `run check@quick:`. The only test with a custom value stops at "not declared", so it never shows the run label or the request being taken from the parameter.

**Decisions**:

tasks

- In tests/test_toolkit_contract.py, add a `perms_depth_undeclared` case near line 194: `llm_permissions` names a depth that `actions` does not declare (e.g. `{"test": {"full": []}}`), and assert that the problem comes from the 'depth not declared' branch at src/mcp_coder_utils/toolkit_contract.py:230-231.
- In tests/test_toolkit_contract.py, near line 79, add a test that sets a custom declared `failing_request` (e.g. `failing_request="check@quick"`) with a fake toolkit whose run of that request fails. Assert that the returned problems start with `run check@quick:`. This shows the request comes from the parameter and the run label uses it.

**Changes**:

applied
applied
applied
