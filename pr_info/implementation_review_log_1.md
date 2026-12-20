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

## Round 2 — 2026-12-20

**Findings**:

src/mcp_coder_utils/toolkit_contract.py:215 — low — `valid and perm_action not in valid` compares against well-formed actions only. A declared action with malformed depths (e.g. `actions={"test": []}`) that has `llm_permissions` entries therefore also gets "describe: llm_permissions['test']: action not declared". The action is declared, so this second problem names the wrong rule. Compare against `info.actions` keys for the "declared" test, and keep `valid` for the depth check.

**Decisions**:

tasks

- At src/mcp_coder_utils/toolkit_contract.py:215, decide whether an `llm_permissions` action is declared by checking the `info.actions` keys instead of `valid`. Keep using `valid` for the depth check only. Then a declared action with malformed depths, such as `actions={"test": []}`, no longer also gets the extra 'action not declared' problem. Add a test row in tests/test_toolkit_contract.py for this case. It should assert that the malformed-depths problem is reported and that no 'llm_permissions['test']: action not declared' problem appears.

**Changes**:

applied
applied

## Round 3 — 2026-12-20

**Findings**:

NO FINDINGS

**Decisions**:

dismiss

**Changes**:

dismiss
