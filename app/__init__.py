from pathlib import Path
from flask import Flask, render_template


def create_app() -> Flask:
    base_dir = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
    )
    app.config["UPLOAD_FOLDER"] = str(base_dir / "uploads")
    app.config["EXPORT_FOLDER"] = str(base_dir / "exports")
    app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024

    from app.routes.api import api_bp

    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
