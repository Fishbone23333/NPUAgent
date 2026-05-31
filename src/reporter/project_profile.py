from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from reporter.resource_application import is_placeholder


REQUIRED_FIELDS = {
    "team_name": "团队名称",
    "contact_name": "联系人",
    "contact_email": "联系邮箱",
    "affiliation": "学校/单位",
    "gitlink_repo": "GitLink 仓库",
}

OPTIONAL_RESOURCE_FIELDS = {
    "requested_npu": "NPU 资源诉求",
    "requested_model_api": "模型 API 诉求",
    "requested_duration": "资源使用周期",
}

PROFILE_ENV_VARS = {
    "team_name": "NPUAGENT_TEAM_NAME",
    "contact_name": "NPUAGENT_CONTACT_NAME",
    "contact_email": "NPUAGENT_CONTACT_EMAIL",
    "affiliation": "NPUAGENT_AFFILIATION",
    "gitlink_repo": "NPUAGENT_GITLINK_REPO",
    "requested_npu": "NPUAGENT_REQUESTED_NPU",
    "requested_model_api": "NPUAGENT_REQUESTED_MODEL_API",
    "requested_duration": "NPUAGENT_REQUESTED_DURATION",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class ProfileFieldCheck:
    field: str
    label: str
    status: str
    detail: str
    masked_value: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_profile(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def build_profile_from_env(
    *,
    base_profile: dict[str, Any],
    env: dict[str, str],
) -> tuple[dict[str, Any], list[str]]:
    profile = dict(base_profile)
    applied_fields: list[str] = []
    for field, env_name in PROFILE_ENV_VARS.items():
        value = str(env.get(env_name, "")).strip()
        if value:
            profile[field] = value
            applied_fields.append(field)
    return profile, applied_fields


def mask_email(value: str) -> str:
    local, _, domain = value.partition("@")
    if not domain:
        return "***"
    if len(local) <= 1:
        masked_local = "*"
    else:
        masked_local = f"{local[0]}***"
    return f"{masked_local}@{domain}"


def mask_value(field: str, value: str) -> str:
    if not value:
        return ""
    if field == "contact_email":
        return mask_email(value)
    if field == "gitlink_repo":
        parsed = urlparse(value)
        if parsed.netloc:
            path_parts = [part for part in parsed.path.split("/") if part]
            tail = "/".join(path_parts[-2:]) if len(path_parts) >= 2 else "/".join(path_parts)
            return f"{parsed.scheme}://{parsed.netloc}/.../{tail}" if tail else f"{parsed.scheme}://{parsed.netloc}/..."
    if len(value) <= 2:
        return "*" * len(value)
    return f"{value[0]}***{value[-1]}"


def validate_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def validate_gitlink_repo(value: str) -> tuple[bool, str]:
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False, "必须是 http(s) URL"
    if "gitlink.org.cn" not in parsed.netloc.lower():
        return False, "建议填写 GitLink 仓库 URL，域名应包含 gitlink.org.cn"
    path_parts = [part for part in parsed.path.split("/") if part]
    if len(path_parts) < 2:
        return False, "GitLink 仓库 URL 应至少包含 owner/repo 两级路径"
    return True, "ok"


def validate_required_field(profile: dict[str, Any], field: str, label: str) -> ProfileFieldCheck:
    value = "" if profile.get(field) is None else str(profile.get(field)).strip()
    if is_placeholder(value):
        return ProfileFieldCheck(field=field, label=label, status="manual_required", detail="字段仍为占位符或未填写")
    if field == "contact_email" and not validate_email(value):
        return ProfileFieldCheck(
            field=field,
            label=label,
            status="invalid",
            detail="邮箱格式不合法",
            masked_value=mask_value(field, value),
        )
    if field == "gitlink_repo":
        ok, detail = validate_gitlink_repo(value)
        if not ok:
            return ProfileFieldCheck(
                field=field,
                label=label,
                status="invalid",
                detail=detail,
                masked_value=mask_value(field, value),
            )
    return ProfileFieldCheck(
        field=field,
        label=label,
        status="pass",
        detail="已填写",
        masked_value=mask_value(field, value),
    )


def validate_optional_field(profile: dict[str, Any], field: str, label: str) -> ProfileFieldCheck:
    value = "" if profile.get(field) is None else str(profile.get(field)).strip()
    if is_placeholder(value):
        return ProfileFieldCheck(field=field, label=label, status="default_ok", detail="未填写时将使用脚本默认诉求")
    return ProfileFieldCheck(
        field=field,
        label=label,
        status="pass",
        detail="已填写",
        masked_value=mask_value(field, value),
    )


def validate_project_profile(*, path: Path) -> dict[str, Any]:
    profile = load_profile(path)
    if profile is None:
        field_checks = [
            ProfileFieldCheck(field=field, label=label, status="manual_required", detail="profile 文件不存在")
            for field, label in REQUIRED_FIELDS.items()
        ]
        optional_checks = [
            ProfileFieldCheck(field=field, label=label, status="default_ok", detail="profile 文件不存在，将使用默认诉求")
            for field, label in OPTIONAL_RESOURCE_FIELDS.items()
        ]
        status = "missing_profile"
    else:
        field_checks = [
            validate_required_field(profile, field, label)
            for field, label in REQUIRED_FIELDS.items()
        ]
        optional_checks = [
            validate_optional_field(profile, field, label)
            for field, label in OPTIONAL_RESOURCE_FIELDS.items()
        ]
        if any(item.status == "invalid" for item in field_checks):
            status = "invalid"
        elif any(item.status == "manual_required" for item in field_checks):
            status = "needs_personal_info"
        else:
            status = "ready_to_generate_application"

    all_checks = field_checks + optional_checks
    counts: dict[str, int] = {}
    for item in all_checks:
        counts[item.status] = counts.get(item.status, 0) + 1

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "profile_path": str(path),
        "profile_exists": profile is not None,
        "ready_to_generate_application": status == "ready_to_generate_application",
        "manual_required": status in {"missing_profile", "needs_personal_info"},
        "invalid": status == "invalid",
        "counts_by_status": dict(sorted(counts.items())),
        "required_field_count": len(REQUIRED_FIELDS),
        "optional_field_count": len(OPTIONAL_RESOURCE_FIELDS),
        "field_checks": [item.to_dict() for item in field_checks],
        "optional_checks": [item.to_dict() for item in optional_checks],
        "raw_values_included": False,
        "privacy_note": (
            "This report intentionally stores only status and masked previews. "
            "Do not include raw contact information in shared cloud handoff artifacts."
        ),
    }


def render_project_profile_validation(payload: dict[str, Any]) -> str:
    lines = [
        "# Project Profile Validation",
        "",
        f"- status: `{payload.get('status')}`",
        f"- profile_exists: `{payload.get('profile_exists')}`",
        f"- ready_to_generate_application: `{payload.get('ready_to_generate_application')}`",
        f"- manual_required: `{payload.get('manual_required')}`",
        f"- invalid: `{payload.get('invalid')}`",
        f"- counts_by_status: `{payload.get('counts_by_status')}`",
        f"- raw_values_included: `{payload.get('raw_values_included')}`",
        "",
        "> 本报告只输出字段状态和脱敏预览，不写入完整联系人信息。",
        "",
        "## Required Fields",
        "",
        "| field | label | status | masked_value | detail |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in payload.get("field_checks", []):
        detail = str(item.get("detail", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"`{item.get('field')}` | "
            f"{item.get('label')} | "
            f"`{item.get('status')}` | "
            f"`{item.get('masked_value') or ''}` | "
            f"{detail} |"
        )

    lines.extend(["", "## Optional Resource Fields", "", "| field | label | status | masked_value | detail |", "| --- | --- | --- | --- | --- |"])
    for item in payload.get("optional_checks", []):
        detail = str(item.get("detail", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"`{item.get('field')}` | "
            f"{item.get('label')} | "
            f"`{item.get('status')}` | "
            f"`{item.get('masked_value') or ''}` | "
            f"{detail} |"
        )

    lines.extend(
        [
            "",
            "## Next Step",
            "",
        ]
    )
    if payload.get("status") == "ready_to_generate_application":
        lines.append("- 运行 `python scripts/generate_resource_application_package.py` 生成可发送申请包。")
    else:
        lines.append("- 复制 `data/project_profile.example.json` 为 `data/project_profile.json`，补齐或修正上述字段后重新校验。")
    lines.append("")
    return "\n".join(lines)
