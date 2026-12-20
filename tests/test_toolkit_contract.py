"""Tests for toolkit_contract module."""

from collections.abc import Callable
from pathlib import Path

import pytest

from mcp_coder_utils.tool_verify import VerifyItem
from mcp_coder_utils.toolkit import (
    ActionRequest,
    ActionResult,
    Finding,
    JsonSchema,
    Toolkit,
    ToolkitInfo,
)
from mcp_coder_utils.toolkit_contract import check_toolkit

SCHEMA: JsonSchema = {
    "type": "object",
    "properties": {},
    "additionalProperties": False,
}


def _result(*keys: str, fix_text: str = "Fix the failing test.") -> ActionResult:
    """Build a "findings" result with one finding per key."""
    return ActionResult(
        status="findings",
        summary="s",
        findings=[Finding(key=k, message="m") for k in keys],
        fix_text=fix_text,
    )


def _info(
    actions: dict[str, list[str]] | None = None,
    llm_permissions: dict[str, dict[str, list[str]]] | None = None,
) -> ToolkitInfo:
    """Build a ToolkitInfo with the conforming fake's defaults."""
    return ToolkitInfo(
        actions=(
            {"test": ["quick"], "check": ["quick"]} if actions is None else actions
        ),
        params_schema=SCHEMA,
        llm_permissions=(
            {"test": {"quick": ["Bash(pytest)"]}}
            if llm_permissions is None
            else llm_permissions
        ),
    )


class _Fake(Toolkit):
    """A toolkit that meets the contract."""

    def describe(self) -> ToolkitInfo:
        return _info()

    def run(self, request: ActionRequest) -> ActionResult:
        return _result("t::a")

    def verify(self, project_dir: Path, action: str | None = None) -> list[VerifyItem]:
        return [
            VerifyItem("a", "ok"),
            VerifyItem("b", "warning"),
            VerifyItem("c", "error"),
        ]

    def prompt_fragments(self) -> dict[str, str]:
        return {"fix.test": "Fix."}


def test_conforming_toolkit(tmp_path: Path) -> None:
    """Test that a conforming toolkit has no problems."""
    assert check_toolkit(_Fake(), tmp_path) == []


def test_undeclared_failing_request(tmp_path: Path) -> None:
    """Test that the failing request must be declared."""
    problems = check_toolkit(_Fake(), tmp_path, failing_request="test@full")
    assert problems == ["run test@full: not declared"]


def test_custom_failing_request_is_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that a declared custom failing request is the one that runs."""

    def run(request: ActionRequest) -> ActionResult:
        if (request.action, request.depth) == ("check", "quick"):
            return ActionResult(status="ok", summary="s")
        return _result("t::a")

    fake = _Fake()
    monkeypatch.setattr(fake, "run", run)
    problems = check_toolkit(fake, tmp_path, failing_request="check@quick")
    assert len(problems) == 2, problems
    assert all(p.startswith("run check@quick:") for p in problems), problems


def test_malformed_action_with_permissions_is_still_declared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that a declared action with malformed depths is not 'not declared'."""
    fake = _Fake()
    monkeypatch.setattr(fake, "describe", lambda: _info(actions={"test": []}))
    problems = check_toolkit(fake, tmp_path)
    assert "describe: action 'test' must map to a non-empty list of str" in problems, (
        problems
    )
    assert not any(
        "llm_permissions['test']: action not declared" in p for p in problems
    )


# Replacement factories: each returns a fresh replacement per test run.


def _raises() -> Callable[..., object]:
    def replacement(*_args: object) -> object:
        raise RuntimeError("boom")

    return replacement


def _returns(value: object) -> Callable[[], Callable[..., object]]:
    def factory() -> Callable[..., object]:
        def replacement(*_args: object) -> object:
            return value

        return replacement

    return factory


def _returns_built(build: Callable[[], object]) -> Callable[[], Callable[..., object]]:
    def factory() -> Callable[..., object]:
        def replacement(*_args: object) -> object:
            return build()

        return replacement

    return factory


def _schema_invalid() -> object:
    info = _info()
    info.params_schema = {"type": 5}
    return info


def _findings_emptied() -> object:
    result = _result("a")
    result.findings = []
    return result


def _finding_wrong_type() -> object:
    result = _result("a")
    result.findings = ["x"]  # type: ignore[list-item]
    return result


def _key_not_str() -> object:
    result = _result("a")
    result.findings = [Finding(key=1, message="m")]  # type: ignore[arg-type]
    return result


def _fix_text_not_str() -> object:
    result = _result("a")
    result.fix_text = None  # type: ignore[assignment]
    return result


def _bad_status_item() -> object:
    item = VerifyItem("a", "ok")
    item.status = "bogus"  # type: ignore[assignment]
    return [item]


def _keys_differ() -> Callable[..., object]:
    results = iter([_result("a"), _result("b")])

    def replacement(*_args: object) -> object:
        return next(results)

    return replacement


def _verify_raises_for_check() -> Callable[..., object]:
    def replacement(_project_dir: Path, action: str | None = None) -> object:
        if action == "check":
            raise RuntimeError("boom")
        return []

    return replacement


@pytest.mark.parametrize(
    ("method", "factory", "prefix"),
    [
        pytest.param("describe", _raises, "describe raised", id="describe_raises"),
        pytest.param(
            "describe", _returns("info"), "describe:", id="describe_wrong_type"
        ),
        pytest.param(
            "describe",
            _returns_built(lambda: _info(actions={})),
            "describe:",
            id="actions_empty",
        ),
        pytest.param(
            "describe",
            _returns_built(lambda: _info(actions={"test": []})),
            "describe:",
            id="depths_empty",
        ),
        pytest.param(
            "describe",
            _returns_built(_schema_invalid),
            "describe:",
            id="schema_invalid",
        ),
        pytest.param(
            "describe",
            _returns_built(lambda: _info(llm_permissions={"lint": {"quick": []}})),
            "describe:",
            id="perms_undeclared",
        ),
        pytest.param(
            "describe",
            _returns_built(lambda: _info(llm_permissions={"test": {"full": []}})),
            "describe: llm_permissions['test']['full']: depth not declared",
            id="perms_depth_undeclared",
        ),
        pytest.param(
            "describe",
            _returns_built(
                lambda: _info(
                    llm_permissions={"test": {"quick": [1]}}  # type: ignore[list-item]
                )
            ),
            "describe:",
            id="perms_not_str",
        ),
        pytest.param(
            "describe",
            _returns_built(
                lambda: _info(
                    llm_permissions={"test": ["x"]}  # type: ignore[dict-item]
                )
            ),
            "describe:",
            id="perms_not_dict",
        ),
        pytest.param("run", _raises, "run test@quick raised", id="run_raises"),
        pytest.param("run", _returns("x"), "run test@quick:", id="run_wrong_type"),
        pytest.param(
            "run",
            _returns_built(lambda: ActionResult(status="ok", summary="s")),
            "run test@quick:",
            id="run_status_ok",
        ),
        pytest.param(
            "run",
            _returns_built(_findings_emptied),
            "run test@quick:",
            id="run_findings_emptied",
        ),
        pytest.param(
            "run", _returns_built(lambda: _result("")), "keys:", id="key_empty"
        ),
        pytest.param("run", _keys_differ, "keys:", id="keys_differ"),
        pytest.param(
            "run",
            _returns_built(lambda: _result("a", fix_text=" ")),
            "fix_text:",
            id="fix_text_empty",
        ),
        pytest.param(
            "run",
            _returns_built(_finding_wrong_type),
            "run test@quick: findings[0] is not a Finding",
            id="finding_wrong_type",
        ),
        pytest.param("run", _returns_built(_key_not_str), "keys:", id="key_not_str"),
        pytest.param(
            "run",
            _returns_built(_fix_text_not_str),
            "fix_text:",
            id="fix_text_not_str",
        ),
        pytest.param(
            "verify",
            _verify_raises_for_check,
            "verify(check) raised",
            id="verify_raises_for_action",
        ),
        pytest.param("verify", _returns("x"), "verify(None):", id="verify_wrong_type"),
        pytest.param(
            "verify",
            _returns_built(lambda: [VerifyItem("", "ok")]),
            "verify(None):",
            id="verify_item_no_name",
        ),
        pytest.param(
            "verify",
            _returns_built(_bad_status_item),
            "verify(None):",
            id="verify_item_bad_status",
        ),
        pytest.param(
            "prompt_fragments",
            _raises,
            "prompt_fragments raised",
            id="prompt_raises",
        ),
        pytest.param(
            "prompt_fragments",
            _returns({"a": 1}),
            "prompt_fragments:",
            id="prompt_wrong_type",
        ),
    ],
)
def test_broken_rule_is_named(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    factory: Callable[[], Callable[..., object]],
    prefix: str,
) -> None:
    """Test that each broken rule is reported under its rule id."""
    fake = _Fake()
    monkeypatch.setattr(fake, method, factory())
    problems = check_toolkit(fake, tmp_path)
    assert any(p.startswith(prefix) for p in problems), problems
