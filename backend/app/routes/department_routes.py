
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models.department import Department
from app.models.organization_member import OrganizationMember
from app.models.complaint import Complaint

department_bp = Blueprint("department", __name__)


@department_bp.route("/<organization_id>", methods=["POST"])
@jwt_required()
def create_department(organization_id):

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    name = data.get("name")
    description = data.get("description")

    if not name or not name.strip():
        return jsonify({"message": "Department name is required"}), 400

    name = name.strip()

    current_user_id = get_jwt_identity()

    # Check whether the user is an admin of this organization
    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization admins can create departments"
        }), 403

    # Prevent duplicate department names
    existing_department = Department.query.filter_by(
        organization_id=organization_id,
        name=name
    ).first()

    if existing_department:
        return jsonify({
            "message": "Department already exists"
        }), 409

    department = Department(
        organization_id=organization_id,
        name=name,
        description=description
    )

    db.session.add(department)
    db.session.commit()

    return jsonify({
        "message": "Department created successfully",
        "department": {
            "id": department.id,
            "organization_id": department.organization_id,
            "name": department.name,
            "description": department.description
        }
    }), 201


# GET ALL DEPARTMENTS
@department_bp.route("/<organization_id>", methods=["GET"])
@jwt_required()
def get_departments(organization_id):

    current_user_id = get_jwt_identity()

    # Verify organization membership
    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization admins can view departments"
        }), 403

    departments = Department.query.filter_by(
        organization_id=organization_id
    ).all()

    return jsonify({
        "message": "Departments retrieved successfully",
        "departments": [
            {
                "id": department.id,
                "name": department.name,
                "description": department.description
            }
            for department in departments
        ]
    }), 200


# UPDATE DEPARTMENT
@department_bp.route("/<organization_id>/<department_id>", methods=["PUT"])
@jwt_required()
def update_department(organization_id, department_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization admins can update departments"
        }), 403

    department = Department.query.filter_by(
        id=department_id,
        organization_id=organization_id
    ).first()

    if not department:
        return jsonify({
            "message": "Department not found"
        }), 404

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    name = data.get("name", department.name)
    description = data.get("description", department.description)

    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "message": "Department name cannot be empty"
        }), 400

    name = name.strip()

    existing = Department.query.filter(
        Department.organization_id == organization_id,
        Department.name == name,
        Department.id != department_id
    ).first()

    if existing:
        return jsonify({
            "message": "Another department already uses this name"
        }), 409

    department.name = name
    department.description = description

    db.session.commit()

    return jsonify({
        "message": "Department updated successfully",
        "department": {
            "id": department.id,
            "name": department.name,
            "description": department.description
        }
    }), 200


# DELETE DEPARTMENT
@department_bp.route("/<organization_id>/<department_id>", methods=["DELETE"])
@jwt_required()
def delete_department(organization_id, department_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization admins can delete departments"
        }), 403

    department = Department.query.filter_by(
        id=department_id,
        organization_id=organization_id
    ).first()

    if not department:
        return jsonify({
            "message": "Department not found"
        }), 404

    # Check whether complaints are assigned to this department
    assigned_complaints = Complaint.query.filter_by(
        department_id=department_id
    ).first()

    if assigned_complaints:
        return jsonify({
            "message": "Cannot delete a department with assigned complaints"
        }), 409

    db.session.delete(department)
    db.session.commit()

    return jsonify({
        "message": "Department deleted successfully"
    }), 200
