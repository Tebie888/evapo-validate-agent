from __future__ import annotations

from pathlib import Path
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"csv"}


class UploadValidationError(ValueError):
    """Raised when an uploaded file does not meet system safety requirements."""


def ensure_csv_file(file: FileStorage) -> str:
    if not file or not file.filename:
        raise UploadValidationError("未检测到上传文件")
    filename = secure_filename(file.filename)
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ALLOWED_EXTENSIONS:
        raise UploadValidationError("仅支持 CSV 文件")
    return filename


def save_upload(file: FileStorage, upload_folder: str) -> Path:
    filename = ensure_csv_file(file)
    folder = Path(upload_folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    file.save(path)
    return path
