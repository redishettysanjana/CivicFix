
import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from supabase import create_client

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()


def create_app():
    app = Flask(__name__)

    app.config.from_object("config.Config")

    # Initialize Supabase Storage
    supabase_url = app.config.get("SUPABASE_URL")
    supabase_key = app.config.get("SUPABASE_SERVICE_KEY")

    if not supabase_url or not supabase_key:
        raise RuntimeError("Supabase Storage credentials are missing")

    app.supabase = create_client(supabase_url, supabase_key)

    db.init_app(app)

    from app.models.organization import Organization
    from app.models.user import User
    from app.models.department import Department
    from app.models.organization_member import OrganizationMember
    from app.models.organization_join_request import OrganizationJoinRequest
    from app.models.complaint import Complaint
    from app.models.complaint_assignment import ComplaintAssignment
    from app.models.complaint_update import ComplaintUpdate
    from app.models.complaint_attachment import ComplaintAttachment
    from app.models.feedback import Feedback
    from app.models.notification import Notification
    from app.models.escalation_rule import EscalationRule
    from app.models.audit_log import AuditLog

    from app.routes.auth import auth_bp
    from app.routes.organization_routes import organization_bp
    from app.routes.department_routes import department_bp
    from app.routes.complaint_routes import complaint_bp

    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(organization_bp, url_prefix="/api/organizations")
    app.register_blueprint(complaint_bp, url_prefix="/api/complaints")
    app.register_blueprint(department_bp, url_prefix="/api/departments")

    @app.route("/")
    def home():
        return {
            "message": "Welcome to CivicFix API!",
            "status": "running"
        }

    return app