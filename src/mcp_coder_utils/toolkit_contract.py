"""Contract test for toolkits: check a toolkit against a sample project."""

import dataclasses
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import get_args

from mcp_coder_utils.tool_verify import VerifyItem, VerifyStatus
from mcp_coder_utils.toolkit import (
    ActionRequest,
    ActionResult,
    Finding,
    Toolkit,
    ToolkitInfo,
)

__all__ = ["check_toolkit"]

_RAISED = object()  # sentinel: the called method raised


def check_toolkit(
    toolkit: Toolkit, project_dir: Path, *, failing_request: str = "test@quick"
) -> list[str]:
    """Check a toolkit against the toolkit contract on a sample project.

    Runs `failing_request` twice, so the sample project must make it report
    findings. Runs write into `project_dir`; pass a throwaway copy. Exceptions
    raised by the toolkit are reported as problems, never re-raised.

    Args:
        toolkit: The toolkit to check.
        project_dir: Root of the sample project. Runs may write into it.
        failing_request: `action@depth` expected to report findings.

    Returns:
        The broken rules, in check order, each starting with its rule id
        (`describe`, `run <request>`, `keys:`, `fix_text:`, `verify(<action>)`,
        `prompt_fragments`). Empty when the toolkit conforms.
    """
    problems: list[str] = []
    action, _, depth = failing_request.partition("@")

    info = _call("describe", toolkit.describe, problems)
    actions = {} if info is _RAISED else _check_info(info, problems)

    run_label = f"run {failing_request}"
    if depth not in actions.get(action, []):
        problems.append(f"{run_label}: not declared")
    else:
        request = ActionRequest(
            action=action, depth=depth, project_dir=project_dir, params={}
        )
        key_sets: list[set[str]] = []
        for n in (1, 2):
            result = _call(run_label, partial(toolkit.run, request), problems)
            if result is _RAISED:
                continue
            keys = _check_result(result, n, run_label, problems)
            if keys is not None:
                key_sets.append(keys)
        if len(key_sets) == 2 and key_sets[0] != key_sets[1]:
            only_1 = sorted(key_sets[0] - key_sets[1])
            only_2 = sorted(key_sets[1] - key_sets[0])
            problems.append(
                f"keys: runs differ — only in run 1: {only_1}; only in run 2: {only_2}"
            )

    allowed = get_args(VerifyStatus)
    for target in [None, *actions]:
        label = f"verify({target})"
        items = _call(label, partial(toolkit.verify, project_dir, target), problems)
        if items is _RAISED:
            continue
        if not isinstance(items, list):
            problems.append(f"{label}: returned {type(items).__name__}, expected list")
            continue
        for i, item in enumerate(items):
            if not isinstance(item, VerifyItem):
                problems.append(f"{label}: [{i}] is not a VerifyItem")
            elif not isinstance(item.name, str) or not item.name:
                problems.append(f"{label}: [{i}] has an empty name")
            elif item.status not in allowed:
                problems.append(f"{label}: [{i}] has invalid status {item.status!r}")

    fragments = _call("prompt_fragments", toolkit.prompt_fragments, problems)
    if fragments is not _RAISED and not (
        isinstance(fragments, dict)
        and all(isinstance(k, str) and isinstance(v, str) for k, v in fragments.items())
    ):
        problems.append("prompt_fragments: must return dict[str, str]")

    return problems


def _call(label: str, fn: Callable[[], object], problems: list[str]) -> object:
    """Call fn, turning an exception into a problem.

    Args:
        label: Rule id prefix for the problem.
        fn: Zero-argument callable to run.
        problems: List the problem is appended to.

    Returns:
        What fn returned, or `_RAISED` if it raised.
    """
    try:
        return fn()
    except Exception as exc:  # the toolkit's exceptions become problems
        problems.append(f"{label} raised: {type(exc).__name__}: {exc}")
        return _RAISED


def _check_result(
    result: object, n: int, label: str, problems: list[str]
) -> set[str] | None:
    """Append problems of one run's result.

    Args:
        result: What `run` returned.
        n: Run number, 1 or 2.
        label: `run <request>` rule id.
        problems: List problems are appended to.

    Returns:
        The run's finding keys, or None when the key set is incomplete.
    """
    if not isinstance(result, ActionResult):
        problems.append(
            f"{label}: run {n} returned {type(result).__name__}, expected ActionResult"
        )
        return None
    if result.status != "findings":
        problems.append(
            f"{label}: run {n} returned status {result.status!r}, expected 'findings'"
        )
        return None
    # Typed as object: a toolkit can set fields to anything after construction.
    findings: object = result.findings
    if not isinstance(findings, list) or not findings:
        problems.append(f"{label}: run {n} returned no findings")
        return None

    keys: set[str] = set()
    complete = True
    for i, finding in enumerate(findings):
        if not isinstance(finding, Finding):
            problems.append(f"{label}: findings[{i}] is not a Finding (run {n})")
            complete = False
            continue
        key: object = finding.key
        if not isinstance(key, str):
            problems.append(
                f"keys: run {n} findings[{i}] key is {type(key).__name__}, expected str"
            )
            complete = False
        elif not key:
            problems.append(f"keys: run {n} findings[{i}] key is empty")
        else:
            keys.add(key)

    fix_text: object = result.fix_text
    if not isinstance(fix_text, str):
        problems.append(f"fix_text: run {n} is {type(fix_text).__name__}, expected str")
    elif not fix_text.strip():
        problems.append(f"fix_text: run {n} is empty")

    return keys if complete else None


def _check_info(info: object, problems: list[str]) -> dict[str, list[str]]:
    """Append describe problems.

    Args:
        info: What `describe` returned.
        problems: List problems are appended to.

    Returns:
        Only the well-formed actions: name mapped to its depths.
    """
    if not isinstance(info, ToolkitInfo):
        problems.append(
            f"describe: returned {type(info).__name__}, expected ToolkitInfo"
        )
        return {}

    valid: dict[str, list[str]] = {}
    if not isinstance(info.actions, dict) or not info.actions:
        problems.append("describe: actions must be a non-empty dict")
    else:
        for name, depths in info.actions.items():
            if (
                isinstance(name, str)
                and isinstance(depths, list)
                and depths
                and all(isinstance(d, str) for d in depths)
            ):
                valid[name] = depths
            else:
                problems.append(
                    f"describe: action {name!r} must map to a non-empty list of str"
                )

    try:
        dataclasses.replace(info)  # re-runs __post_init__ on params_schema
    except Exception as exc:  # any failure means the schema is invalid
        problems.append(f"describe: invalid params_schema: {exc}")

    perms: object = info.llm_permissions
    if not isinstance(perms, dict):
        problems.append("describe: llm_permissions must be a dict")
        return valid
    declared = info.actions if isinstance(info.actions, dict) else {}
    for perm_action, per_action in perms.items():
        if declared and perm_action not in declared:
            problems.append(
                f"describe: llm_permissions[{perm_action!r}]: action not declared"
            )
        if not isinstance(per_action, dict):
            problems.append(
                f"describe: llm_permissions[{perm_action!r}] must be a dict"
            )
            continue
        for perm_depth, grants in per_action.items():
            where = f"llm_permissions[{perm_action!r}][{perm_depth!r}]"
            if not isinstance(grants, list) or not all(
                isinstance(g, str) for g in grants
            ):
                problems.append(f"describe: {where} must be a list of str")
            if perm_action in valid and perm_depth not in valid[perm_action]:
                problems.append(f"describe: {where}: depth not declared")
    return valid
