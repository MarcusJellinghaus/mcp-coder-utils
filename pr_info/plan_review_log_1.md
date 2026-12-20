# review-plan review log 1

## Round 1 — 2026-12-20

**Findings**:

pr_info/steps/step_1.md:102 — medium — The test table has no row for a result whose status is `findings` but whose `findings` list was emptied after construction. The issue requires that this status/findings consistency is re-checked because the dataclass is mutable, and the ALGORITHM at step_1.md:51 checks for "no findings". Without a row, nothing proves that branch works, and the acceptance criterion "one broken fake per rule" is not met. Add a row: `run_findings_emptied` | run | `_result("a")` with `.findings = []` set afterwards | `run test@quick:`.
pr_info/steps/step_1.md:67 — medium — The `llm_permissions` check only covers a value that is not a dict at the top level. A per-action value that is not a dict (e.g. `{"test": ["x"]}`) is not handled, so walking it would raise inside `check_toolkit` itself. That breaks the promise that the function always returns `list[str]` (summary.md:18). Specify that such a value is reported as `describe: llm_permissions[<action>] must be a dict`, and add a matching test row (e.g. `perms_not_dict`).
pr_info/steps/step_1.md:64 — low — `_check_info` returns `{}` as soon as `actions` is bad, so a broken `params_schema` or `llm_permissions` in the same `ToolkitInfo` is never reported. This goes against "every broken rule is named" (issue Decisions; summary.md:19). Run the schema check before returning early, or document the short-circuit as intended.

**Decisions**:

tasks

- In pr_info/steps/step_1.md test table (around line 102), add a row `run_findings_emptied` | run | `_result("a")` with `.findings = []` set after construction | expected message `run test@quick:` (status/findings mismatch), so the mutable-dataclass consistency branch from the ALGORITHM at step_1.md:51 has its own broken fake.
- In pr_info/steps/step_1.md (around line 67), extend the `llm_permissions` check: report each per-action value that is not a dict as `describe: llm_permissions[<action>] must be a dict` and do not walk into it, so `check_toolkit` keeps returning `list[str]` and never raises. Add a matching test row `perms_not_dict` (e.g. `{"test": ["x"]}`).
- In pr_info/steps/step_1.md (around line 64), change `_check_info` so that a bad `actions` value does not stop checks that don't depend on it. At minimum, always run the `params_schema` check. If the `llm_permissions` checks need valid actions, say in the step that skipping them is intended in that case.

**Changes**:

applied
applied
applied
applied
