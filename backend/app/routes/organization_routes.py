
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.user import User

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


# ADD ORGANIZATION MEMBER
@organization_bp.route("/<organization_id>/members", methods=["POST"])
@jwt_required()
def add_organization_member(organization_id):

    current_user_id = get_jwt_identity()

    # Check whether the current user is an organization admin
    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not admin:
        return jsonify({
            "message": "Only organization admins can add members"
        }), 403

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    user_id = data.get("user_id")
    role = data.get("role")

    if not user_id or not role:
        return jsonify({
            "message": "User ID and role are required"
        }), 400

    if role not in ["officer", "resident"]:
        return jsonify({
            "message": "Role must be officer or resident"
        }), 400

    user = User.query.get(user_id)

    if not user:
        return jsonify({
            "message": "User not found"
        }), 404

    existing_membership = OrganizationMember.query.filter_by(
        user_id=user_id,
        organization_id=organization_id
    ).first()

    if existing_membership:
        return jsonify({
            "message": "User is already a member of this organization"
        }), 409

    membership = OrganizationMember(
        user_id=user_id,
        organization_id=organization_id,
        role=role
    )

    db.session.add(membership)
    db.session.commit()

    return jsonify({
        "message": "Member added successfully",
        "membership": {
            "user_id": user.id,
            "organization_id": organization_id,
            "role": role
        }
    }), 201


# GET ORGANIZATION MEMBERS
@organization_bp.route("/<organization_id>/members", methods=["GET"])
@jwt_required()
def get_organization_members(organization_id):

    current_user_id = get_jwt_identity()

    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not admin:
        return jsonify({
            "message": "Only organization admins can view members"
        }), 403

    memberships = OrganizationMember.query.filter_by(
        organization_id=organization_id
    ).all()

    members = []

    for membership in memberships:
        user = User.query.get(membership.user_id)

        if user:
            members.append({
                "user_id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "role": membership.role
            })

    return jsonify({
        "message": "Organization members retrieved successfully",
        "members": members
    }), 200


# REMOVE ORGANIZATION MEMBER
@organization_bp.route(
    "/<organization_id>/members/<user_id>",
    methods=["DELETE"]
)
@jwt_required()
def remove_organization_member(organization_id, user_id):

    current_user_id = get_jwt_identity()

    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not admin:
        return jsonify({
            "message": "Only organization admins can remove members"
        }), 403

    membership = OrganizationMember.query.filter_by(
        user_id=user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({
            "message": "Organization member not found"
        }), 404

    # Prevent removal of the last organization admin
    if membership.role == "admin":
        admin_count = OrganizationMember.query.filter_by(
            organization_id=organization_id,
            role="admin"
        ).count()

        if admin_count <= 1:
            return jsonify({
                "message": "Cannot remove the last organization admin"
            }), 409

    db.session.delete(membership)
    db.session.commit()

    return jsonify({
        "message": "Member removed successfully"
    }), 200

# GET CURRENT USER'S ORGANIZATION ROLE
@organization_bp.route("/<organization_id>/my-role", methods=["GET"])
@jwt_required()
def get_my_organization_role(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({
            "message": "You are not a member of this organization"
        }), 404

    organization = Organization.query.get(organization_id)

    if not organization:
        return jsonify({
            "message": "Organization not found"
        }), 404

    return jsonify({
        "message": "Organization role retrieved successfully",
        "organization_id": organization_id,
        "organization_name": organization.name,
        "organization_type": organization.organization_type,
        "role": membership.role
    }), 200
