from decimal import Decimal
from pathlib import Path

from flask import Flask
from flask_cors import CORS
from flask.json.provider import DefaultJSONProvider

from app.config import Config
from app.common.db import close_db
from app.common.database_init import initialize_database
from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.catalog import catalog_bp
from app.routes.profile import profile_bp
from app.routes.student import student_bp
from app.routes.teacher import teacher_bp
from app.common.errors import register_error_handlers


class StudyJSONProvider(DefaultJSONProvider):
    def default(self, value):
        if isinstance(value, Decimal):
            return float(value)
        return super().default(value)


def create_app():
    app = Flask(__name__)
    app.json = StudyJSONProvider(app)
    app.config.from_object(Config)
    initialize_database(app.config)
    Path(app.config["AVATAR_UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    CORS(app, resources={r"/api/*": {"origins": app.config["FRONTEND_ORIGINS"]}})
    app.teardown_appcontext(close_db)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(profile_bp, url_prefix="/api/profile")
    app.register_blueprint(catalog_bp, url_prefix="/api/courses")
    app.register_blueprint(student_bp, url_prefix="/api/student")
    app.register_blueprint(teacher_bp, url_prefix="/api/teacher")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    register_error_handlers(app)

    @app.get("/api/health")
    def health_check():
        return {"success": True, "data": {"status": "ok"}, "message": ""}

    return app
