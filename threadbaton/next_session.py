"""One manual handoff. These preferences grant no host permissions."""
from dataclasses import dataclass
import re
from typing import Optional

EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
RUN_MODES = ("default", "read-only", "workspace-write", "full-access", "auto-approve")


@dataclass(frozen=True)
class ManualOptions:
    model: Optional[str] = None
    reasoning_effort: Optional[str] = None
    run_mode: Optional[str] = None

    def __post_init__(self):
        if self.model is not None and (not isinstance(self.model, str) or
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", self.model)):
            raise ValueError("Expected a model ID / 请填写模型 ID")
        if self.reasoning_effort is not None and self.reasoning_effort not in EFFORTS:
            raise ValueError("Invalid --effort / 请检查思考强度")
        if self.run_mode is not None and self.run_mode not in RUN_MODES:
            raise ValueError("Invalid --run-mode / 请检查运行模式")

    def requested(self, source=None):
        return {
            "model": self.model or getattr(source, "model", None) or "inherit",
            "reasoning_effort": (self.reasoning_effort or
                                 getattr(source, "reasoning_effort", None) or "inherit"),
            "run_mode": self.run_mode or "inherit",
            "permissions_verified": False,
            "instructions": "Confirm permissions in Codex / 请在 Codex 中自行确认权限，仍需明确授权",
        }

    def desktop_overrides(self):
        return {k: v for k, v in (("model", self.model), ("thinking", self.reasoning_effort)) if v}


LABELS = {"model": "模型", "reasoning_effort": "思考强度",
          "sandbox": "工作区权限", "approval_policy": "审批策略"}
PERMISSIONS = {"sandbox", "approval_policy"}


def clean_settings(values):
    """Only pass simple host identifiers through to the table and handoff."""
    if not isinstance(values, dict) or values.keys() - LABELS.keys():
        raise ValueError("Invalid settings fields")
    result = {}
    for key in LABELS:
        value = values.get(key)
        if value is not None and (not isinstance(value, str) or
                                  not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,127}", value)):
            raise ValueError("Invalid setting " + key)
        result[key] = None if value in ("inherit", "unknown") else value
    return result


def preview(source, options):
    source = clean_settings(source)
    expected = dict(source)
    expected.update({k: v for k, v in (("model", options.model),
                                       ("reasoning_effort", options.reasoning_effort)) if v})
    if options.run_mode == "auto-approve":
        expected["approval_policy"] = "never"
    elif options.run_mode == "default":
        # Host defaults vary. Require a new check instead of guessing.
        expected.update(sandbox=None, approval_policy=None)
    elif options.run_mode:
        expected["sandbox"] = ("danger-full-access" if options.run_mode == "full-access"
                               else options.run_mode)
    lines = ["| 设置 | 当前 | 本次预期 | 操作 |", "|---|---|---|---|"]
    for key, label in LABELS.items():
        old, new = source[key], expected[key]
        if key in PERMISSIONS:
            action = "请在 Codex 中手动设置并核实" if old != new or not new else "请在 Codex 中核实"
        else:
            action = "需核实" if not new else "继承" if old == new else "仅本次指定"
        lines.append(f"| {label} | {old or '未知'} | {new or '未知'} | {action} |")
    return {"expected_settings": expected, "settings_table": "\n".join(lines)}


def compare(expected, actual):
    expected, actual = clean_settings(expected), clean_settings(actual)
    lines = ["| 设置 | 本次预期 | 实际 | 结果 |", "|---|---|---|---|"]
    issues = {}
    for key, label in LABELS.items():
        want, got = expected[key], actual[key]
        result = "一致"
        if not want or not got:
            result = "未核实"
            issues[key] = "unknown"
        elif want != got:
            result = "不一致"
            issues[key] = "mismatch"
        if key in PERMISSIONS and key in issues:
            result += "，请在 Codex 中手动核实或调整后重新核对"
        lines.append(f"| {label} | {want or '未知'} | {got or '未知'} | {result} |")
    return {"actual_settings": actual, "settings_issues": issues,
            "settings_verified": not issues, "settings_table": "\n".join(lines)}
