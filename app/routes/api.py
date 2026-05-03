from __future__ import annotations

from pathlib import Path
from flask import Blueprint, current_app, jsonify, request, send_file

from app.services.agent_engine import generate_agent_report
from app.services.basin_balance import validate_basin_balance
from app.services.extreme_event import validate_extreme_event_response
from app.services.point_validation import validate_point_file
from app.services.report_builder import export_report_bundle
from app.utils.file_guard import UploadValidationError, save_upload

api_bp = Blueprint("api", __name__)
BASE_DIR = Path(__file__).resolve().parents[2]
SAMPLE_DIR = BASE_DIR / "sample_data"


@api_bp.get("/health")
def health():
    return jsonify({"ok": True, "service": "EvapoValidate Agent"})


def _handle_upload(scale: str):
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "请上传 CSV 文件"}), 400
    try:
        path = save_upload(request.files["file"], current_app.config["UPLOAD_FOLDER"])
        if scale == "point":
            result = validate_point_file(path)
        elif scale == "basin":
            result = validate_basin_balance(path)
        elif scale == "transition":
            result = validate_extreme_event_response(path)
        else:
            return jsonify({"ok": False, "error": "未知评价尺度"}), 400
        agent_report = generate_agent_report(result)
        return jsonify({"ok": True, "result": result, "agent_report": agent_report})
    except UploadValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:  # pragma: no cover
        return jsonify({"ok": False, "error": f"分析失败：{exc}"}), 500


@api_bp.post("/validate/point")
def validate_point():
    return _handle_upload("point")


@api_bp.post("/validate/basin")
def validate_basin():
    return _handle_upload("basin")


@api_bp.post("/validate/transition")
def validate_transition():
    return _handle_upload("transition")


@api_bp.get("/sample/<scale>")
def sample(scale: str):
    sample_map = {
        "point": SAMPLE_DIR / "point_validation.csv",
        "basin": SAMPLE_DIR / "basin_balance.csv",
        "transition": SAMPLE_DIR / "extreme_event.csv",
    }
    path = sample_map.get(scale)
    if not path or not path.exists():
        return jsonify({"ok": False, "error": "示例数据不存在"}), 404
    if scale == "point":
        result = validate_point_file(path)
    elif scale == "basin":
        result = validate_basin_balance(path)
    else:
        result = validate_extreme_event_response(path)
    return jsonify({"ok": True, "result": result, "agent_report": generate_agent_report(result)})


@api_bp.post("/export")
def export_bundle():
    payload = request.get_json(silent=True) or {}
    result = payload.get("result")
    agent_report = payload.get("agent_report")
    if not result or not agent_report:
        return jsonify({"ok": False, "error": "缺少导出数据"}), 400
    path = export_report_bundle(result, agent_report, current_app.config["EXPORT_FOLDER"])
    return send_file(path, as_attachment=True, download_name=path.name)
