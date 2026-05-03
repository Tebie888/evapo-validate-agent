from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def to_markdown(result: dict, agent_report: dict) -> str:
    lines = [
        "# EvapoValidate Agent 验证报告",
        "",
        f"生成时间：{agent_report.get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}",
        f"评价尺度：{result.get('scale', 'unknown')}",
        f"综合评级：{agent_report.get('grade', '未评级')}",
        "",
        "## 结果摘要",
        "",
        agent_report.get("summary_text", ""),
        "",
        "## 指标结果",
        "",
        "```json",
        json.dumps(result.get("summary", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## Agent 诊断流程",
        "",
    ]
    for step in agent_report.get("steps", []):
        lines.extend([
            f"### {step.get('name')}",
            f"角色：{step.get('role')}",
            "",
            f"结论：{step.get('conclusion')}",
            "",
            "建议/动作：",
        ])
        for action in step.get("actions", []):
            lines.append(f"- {action}")
        lines.append("")
    return "\n".join(lines)


def export_report_bundle(result: dict, agent_report: dict, export_folder: str) -> Path:
    folder = Path(export_folder)
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    md_content = to_markdown(result, agent_report)
    json_content = json.dumps({"result": result, "agent_report": agent_report}, ensure_ascii=False, indent=2)

    md_path = folder / f"evapo_validate_report_{timestamp}.md"
    json_path = folder / f"evapo_validate_result_{timestamp}.json"
    zip_path = folder / f"evapo_validate_bundle_{timestamp}.zip"

    md_path.write_text(md_content, encoding="utf-8")
    json_path.write_text(json_content, encoding="utf-8")
    with ZipFile(zip_path, "w", ZIP_DEFLATED) as zf:
        zf.write(md_path, md_path.name)
        zf.write(json_path, json_path.name)
    return zip_path
