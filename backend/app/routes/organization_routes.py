
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember

organization_bp = Blueprint("organization", __name__)


@organization_bp.route("/register", methods=["POST"])
@jwt_required()
def register_organization():

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    name = data.get("name")
    organization_type = data.get("organization_type")

    if not name or not organization_type:
        return jsonify({
            "message": "Organization name and type are required"
        }), 400

    current_user_id = get_jwt_identity()

    organization = Organization(
        name=name,
        organization_type=organization_type
    )

    db.session.add(organization)
    db.session.flush()

    membership = OrganizationMember(
        user_id=current_user_id,
        organization_id=organization.id,
        role="admin"
    )

    db.session.add(membership)
    db.session.commit()

    return jsonify({
        "message": "Organization registered successfully",
        "organization": {
            "id": organization.id,
            "name": organization.name,
            "organization_type": organization.organization_type
        }
    }), 201
