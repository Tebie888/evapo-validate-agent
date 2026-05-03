from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any


@dataclass
class AgentStep:
    name: str
    role: str
    conclusion: str
    actions: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _grade_text(result: dict[str, Any]) -> str:
    summary = result.get("summary", {})
    return str(summary.get("grade", "未评级"))


def _build_data_quality_step(result: dict[str, Any]) -> AgentStep:
    records = result.get("records", 0)
    scale = result.get("scale", "unknown")
    if records >= 30:
        conclusion = "样本量较充足，可以进行稳定的统计评价。"
    elif records >= 10:
        conclusion = "样本量基本可用，但建议补充更长时间序列。"
    else:
        conclusion = "样本量偏少，当前结论只能作为初步诊断。"
    return AgentStep(
        name="Data Quality Agent",
        role="检查数据完整性与评价尺度适配性",
        conclusion=f"{scale} 尺度数据共 {records} 条记录。{conclusion}",
        actions=[
            "检查关键字段是否缺失",
            "识别数值字段中的空值与异常值",
            "判断样本量是否满足稳定统计需求",
        ],
    )


def _build_error_diagnosis_step(result: dict[str, Any]) -> AgentStep:
    scale = result.get("scale")
    summary = result.get("summary", {})
    grade = _grade_text(result)
    actions = []
    if scale == "point":
        r = summary.get("r")
        rmse = summary.get("rmse")
        mre = summary.get("mre")
        conclusion = f"点尺度结果为 {grade}。R={r}，RMSE={rmse}，MRE={mre}。"
        actions = ["判断产品与站点观测的一致性", "检查站点尺度代表性误差", "识别系统性高估或低估"]
    elif scale == "basin":
        closure = summary.get("mean_abs_relative_closure_error")
        conclusion = f"面尺度结果为 {grade}。平均相对闭合误差为 {closure}。"
        actions = ["计算 ETwb = P - Q - ΔS", "对比产品 ET 与水量平衡 ET", "识别流域尺度闭合偏差"]
    elif scale == "transition":
        rate = summary.get("direction_match_rate")
        err = summary.get("mean_weighted_error")
        conclusion = f"过渡尺度结果为 {grade}。方向一致率为 {rate}，加权响应误差为 {err}。"
        actions = ["判断极端事件响应方向是否一致", "计算严重度加权误差", "识别干旱或强降水条件下的响应不足"]
    else:
        conclusion = "暂未识别评价尺度。"
    return AgentStep("Error Diagnosis Agent", "解释误差指标并定位风险", conclusion, actions)


def _build_recommendation_step(result: dict[str, Any]) -> AgentStep:
    grade = _grade_text(result)
    scale = result.get("scale")
    suggestions = []
    if grade.startswith("A"):
        conclusion = "当前产品表现较稳定，可作为后续分析的主要数据源。"
        suggestions = ["保留当前产品作为基准", "补充更多年份进行稳健性验证", "在报告中突出其适用区域和时段"]
    elif grade.startswith("B"):
        conclusion = "当前产品基本可用，但建议配合校正或多产品对比。"
        suggestions = ["与至少一个同类 ET 产品进行交叉验证", "按季节或地貌分区计算误差", "对高误差月份进行单独说明"]
    elif grade.startswith("C"):
        conclusion = "当前产品存在明显误差，直接使用风险较高。"
        suggestions = ["尝试偏差订正", "扩大地面站点或流域验证样本", "将结论限定在误差较小的区域"]
    else:
        conclusion = "当前产品验证风险较高，不建议直接作为唯一依据。"
        suggestions = ["优先检查原始数据单位和时间尺度", "更换或补充其他 ET 产品", "将当前结果作为问题分析而非最终结论"]

    if scale == "transition":
        suggestions.append("针对极端干旱和强降水事件分别讨论产品响应机制")
    if scale == "basin":
        suggestions.append("补充降水、径流和储量变化数据来源说明")
    if scale == "point":
        suggestions.append("说明站点代表性与像元尺度不匹配问题")

    return AgentStep("Research Recommendation Agent", "生成论文与答辩可用建议", conclusion, suggestions)


def generate_agent_report(result: dict[str, Any]) -> dict[str, Any]:
    steps = [
        _build_data_quality_step(result),
        _build_error_diagnosis_step(result),
        _build_recommendation_step(result),
    ]
    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "project": "EvapoValidate Agent",
        "scale": result.get("scale", "unknown"),
        "grade": _grade_text(result),
        "steps": [s.to_dict() for s in steps],
        "summary_text": build_summary_text(result, steps),
    }
    return report


def build_summary_text(result: dict[str, Any], steps: list[AgentStep]) -> str:
    scale_name = {
        "point": "点尺度验证",
        "basin": "面尺度验证",
        "transition": "过渡尺度验证",
    }.get(result.get("scale"), "综合验证")
    lines = [f"本次完成 {scale_name} 分析，系统评级为：{_grade_text(result)}。"]
    for step in steps:
        lines.append(f"{step.name}：{step.conclusion}")
    lines.append("建议在正式报告中同步说明数据来源、时间尺度、空间尺度和误差产生原因，避免只给出单一指标。")
    return "\n".join(lines)
