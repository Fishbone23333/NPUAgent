# Project Profile Validation

- status: `missing_profile`
- profile_exists: `False`
- ready_to_generate_application: `False`
- manual_required: `True`
- invalid: `False`
- counts_by_status: `{'default_ok': 3, 'manual_required': 5}`
- raw_values_included: `False`

> 本报告只输出字段状态和脱敏预览，不写入完整联系人信息。

## Required Fields

| field | label | status | masked_value | detail |
| --- | --- | --- | --- | --- |
| `team_name` | 团队名称 | `manual_required` | `` | profile 文件不存在 |
| `contact_name` | 联系人 | `manual_required` | `` | profile 文件不存在 |
| `contact_email` | 联系邮箱 | `manual_required` | `` | profile 文件不存在 |
| `affiliation` | 学校/单位 | `manual_required` | `` | profile 文件不存在 |
| `gitlink_repo` | GitLink 仓库 | `manual_required` | `` | profile 文件不存在 |

## Optional Resource Fields

| field | label | status | masked_value | detail |
| --- | --- | --- | --- | --- |
| `requested_npu` | NPU 资源诉求 | `default_ok` | `` | profile 文件不存在，将使用默认诉求 |
| `requested_model_api` | 模型 API 诉求 | `default_ok` | `` | profile 文件不存在，将使用默认诉求 |
| `requested_duration` | 资源使用周期 | `default_ok` | `` | profile 文件不存在，将使用默认诉求 |

## Next Step

- 复制 `data/project_profile.example.json` 为 `data/project_profile.json`，补齐或修正上述字段后重新校验。
