import os
import uuid

from flask import current_app, send_from_directory
from flask import Blueprint, request, jsonify, url_for
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models.complaint import Complaint
from app.models.organization_member import OrganizationMember
from app.models.complaint_update import ComplaintUpdate
from app.models.complaint_assignment import ComplaintAssignment
from app.models.complaint_attachment import ComplaintAttachment
from app.models.feedback import Feedback
from app.models.notification import Notification
from datetime import timedelta
from app.models.escalation_rule import EscalationRule
from app.models.audit_log import AuditLog

complaint_bp = Blueprint("complaint", __name__)


def create_notification(user_id, complaint_id, message):
    notification = Notification(
        user_id=user_id, complaint_id=complaint_id, message=message
    )
    db.session.add(notification)


# SUBMIT COMPLAINT
@complaint_bp.route("/<organization_id>", methods=["POST"])
@jwt_required()
def submit_complaint(organization_id):

    current_user_id = get_jwt_identity()

    # Check organization membership
    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "You are not a member of this organization"}), 403

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    # Get complaint details
    title = data.get("title")
    description = data.get("description")
    category = data.get("category")

    # Validate complaint details
    if not isinstance(title, str) or not title.strip():
        return jsonify({"message": "Valid title is required"}), 400

    if not isinstance(description, str) or not description.strip():
        return jsonify({"message": "Valid description is required"}), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({"message": "Valid category is required"}), 400

    if len(title.strip()) > 200:
        return jsonify({"message": "Title cannot exceed 200 characters"}), 400

    if len(category.strip()) > 100:
        return jsonify({"message": "Category cannot exceed 100 characters"}), 400

    # Create complaint
    complaint = Complaint(
        organization_id=organization_id,
        reported_by=current_user_id,
        title=title.strip(),
        description=description.strip(),
        category=category.strip(),
    )

    db.session.add(complaint)
    db.session.flush()

    # Notify organization admins
    admins = OrganizationMember.query.filter_by(
        organization_id=organization_id, role="admin"
    ).all()

    for admin in admins:
        create_notification(
            admin.user_id, complaint.id, f"New complaint submitted: {complaint.title}"
        )

    # Create audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_created",
        entity_type="complaint",
        entity_id=complaint.id,
        details=f"New complaint created: {complaint.title}",
    )

    db.session.add(audit)

    db.session.commit()

    return (
        jsonify(
            {
                "message": "Complaint submitted successfully",
                "complaint": {
                    "id": complaint.id,
                    "title": complaint.title,
                    "description": complaint.description,
                    "category": complaint.category,
                    "priority": complaint.priority,
                    "status": complaint.status,
                },
            }
        ),
        201,
    )
    # Resident edits a complaint before it is assigned or reviewed


@complaint_bp.route("/<organization_id>/<complaint_id>", methods=["PUT"])
@jwt_required()
def edit_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "You can only edit your own complaints"}), 403

    if complaint.status != "submitted":
        return jsonify({"message": "Only submitted complaints can be edited"}), 400

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    title = data.get("title")
    description = data.get("description")
    category = data.get("category")

    if not isinstance(title, str) or not title.strip():
        return jsonify({"message": "Valid title is required"}), 400

    if not isinstance(description, str) or not description.strip():
        return jsonify({"message": "Valid description is required"}), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({"message": "Valid category is required"}), 400

    if len(title.strip()) > 200:
        return jsonify({"message": "Title cannot exceed 200 characters"}), 400

    if len(category.strip()) > 100:
        return jsonify({"message": "Category cannot exceed 100 characters"}), 400

    complaint.title = title.strip()
    complaint.description = description.strip()
    complaint.category = category.strip()

    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_updated",
        entity_type="complaint",
        entity_id=complaint.id,
        details="Resident edited complaint details",
    )

    db.session.add(audit)
    db.session.commit()

    return jsonify({"message": "Complaint updated successfully"}), 200


# Resident cancels a complaint before it enters review
@complaint_bp.route("/<organization_id>/<complaint_id>", methods=["DELETE"])
@jwt_required()
def cancel_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "You can only cancel your own complaints"}), 403

    if complaint.status != "submitted":
        return jsonify({"message": "Only submitted complaints can be cancelled"}), 400

    old_status = complaint.status
    complaint.status = "cancelled"

    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_cancelled",
        entity_type="complaint",
        entity_id=complaint.id,
        details="Resident cancelled the complaint",
    )

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="cancelled",
        comment="Resident cancelled the complaint",
    )

    db.session.add(audit)
    db.session.add(update)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Complaint cancelled successfully",
                "new_status": complaint.status,
            }
        ),
        200,
    )


# GET ALL COMPLAINTS
@complaint_bp.route("/<organization_id>", methods=["GET"])
@jwt_required()
def get_complaints(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return (
            jsonify({"message": "Only organization admins can view all complaints"}),
            403,
        )

    # Get pagination parameters
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    # Validate pagination values
    if page < 1:
        return jsonify({"message": "Page must be at least 1"}), 400

    if per_page < 1:
        return jsonify({"message": "Per page must be at least 1"}), 400

    # Limit maximum complaints per page
    per_page = min(per_page, 100)

    # Fetch complaints with pagination
    pagination = (
        Complaint.query.filter_by(organization_id=organization_id)
        .order_by(Complaint.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    complaints = pagination.items

    return (
        jsonify(
            {
                "message": "Complaints retrieved successfully",
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total_complaints": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev,
                "complaints": [
                    {
                        "id": complaint.id,
                        "title": complaint.title,
                        "description": complaint.description,
                        "category": complaint.category,
                        "priority": complaint.priority,
                        "status": complaint.status,
                        "reported_by": complaint.reported_by,
                        "created_at": complaint.created_at.isoformat(),
                    }
                    for complaint in complaints
                ],
            }
        ),
        200,
    )


# GET COMPLAINT BY ID
@complaint_bp.route("/<organization_id>/<complaint_id>", methods=["GET"])
@jwt_required()
def get_complaint_by_id(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "Access denied"}), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    # Admins can view all complaints in their organization
    if membership.role == "admin":
        pass

    # Residents can view only complaints they reported
    elif membership.role == "resident":
        if str(complaint.reported_by) != str(current_user_id):
            return jsonify({"message": "Access denied"}), 403

    # Officers can view only complaints assigned to them
    elif membership.role == "officer":

        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id, officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({"message": "Access denied"}), 403

    else:
        return jsonify({"message": "Access denied"}), 403

    return (
        jsonify(
            {
                "message": "Complaint fetched successfully",
                "complaint": {
                    "id": complaint.id,
                    "title": complaint.title,
                    "description": complaint.description,
                    "category": complaint.category,
                    "priority": complaint.priority,
                    "status": complaint.status,
                    "reported_by": complaint.reported_by,
                    "created_at": complaint.created_at,
                },
            }
        ),
        200,
    )


# UPDATE COMPLAINT STATUS
@complaint_bp.route("/<organization_id>/<complaint_id>/status", methods=["PUT"])
@jwt_required()
def update_complaint_status(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    # Check organization membership
    membership = OrganizationMember.query.filter(
        OrganizationMember.user_id == current_user_id,
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.role.in_(["admin", "officer"]),
    ).first()

    if not membership:
        return (
            jsonify(
                {"message": "Only admins and officers can update complaint status"}
            ),
            403,
        )

    # Find complaint
    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    # Validate request
    data = request.get_json()

    if not data or not isinstance(data.get("status"), str):
        return jsonify({"message": "New status is required"}), 400

    new_status = data["status"].strip().lower()
    old_status = complaint.status

    # Allowed transitions for admins
    admin_transitions = {
        "submitted": ["under_review"],
        "reopened": ["under_review"],
        "escalated": ["under_review"],
    }

    # Allowed transitions for officers
    officer_transitions = {"assigned": ["in_progress"], "in_progress": ["resolved"]}

    # Check admin permissions
    if membership.role == "admin":

        if new_status not in admin_transitions.get(old_status, []):
            return (
                jsonify({"message": "Admin cannot perform this status transition"}),
                400,
            )

    # Check officer permissions
    elif membership.role == "officer":

        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id, officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({"message": "You are not assigned to this complaint"}), 403

        if new_status not in officer_transitions.get(old_status, []):
            return jsonify({"message": "Invalid status transition for officer"}), 400

        # Require evidence before resolving
        if new_status == "resolved":

            evidence = ComplaintAttachment.query.filter_by(
                complaint_id=complaint.id, attachment_type="resolution_evidence"
            ).first()

            if not evidence:
                return (
                    jsonify({"message": "Upload resolution evidence before resolving"}),
                    400,
                )

    # Update status
    complaint.status = new_status

    # Save complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status=new_status,
        comment=data.get("comment"),
    )

    db.session.add(update)

    db.session.add(update)

    # Record action in audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_status_updated",
        entity_type="complaint",
        entity_id=complaint.id,
        details=f"Status changed from {old_status} to {new_status}",
    )

    db.session.add(audit)

    # Notify complaint reporter
    create_notification(
        complaint.reported_by,
        complaint.id,
        f"Your complaint status changed to: {new_status}",
    )

    db.session.commit()

    return (
        jsonify(
            {
                "message": "Complaint status updated successfully",
                "old_status": old_status,
                "new_status": new_status,
            }
        ),
        200,
    )


# GET COMPLAINT HISTORY
@complaint_bp.route("/<organization_id>/<complaint_id>/history", methods=["GET"])
@jwt_required()
def get_complaint_history(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "Access denied"}), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if membership.role == "resident":
        if str(complaint.reported_by) != str(current_user_id):
            return jsonify({"message": "Access denied"}), 403

    elif membership.role == "officer":
        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id, officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({"message": "Access denied"}), 403

    elif membership.role != "admin":
        return jsonify({"message": "Access denied"}), 403

    updates = (
        ComplaintUpdate.query.filter_by(complaint_id=complaint_id)
        .order_by(ComplaintUpdate.created_at.asc())
        .all()
    )

    return (
        jsonify(
            {
                "message": "Complaint history retrieved successfully",
                "history": [
                    {
                        "old_status": update.old_status,
                        "new_status": update.new_status,
                        "updated_by": update.updated_by,
                        "comment": update.comment,
                        "created_at": update.created_at.isoformat(),
                    }
                    for update in updates
                ],
            }
        ),
        200,
    )


@complaint_bp.route("/<organization_id>/<complaint_id>/assign", methods=["POST"])
@jwt_required()
def assign_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    # 1. Check admin permission
    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not admin:
        return (
            jsonify({"message": "Only organization admins can assign complaints"}),
            403,
        )

    # 2. Find complaint
    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    # 3. Complaint must be under review
    if complaint.status != "under_review":
        return jsonify({"message": "Only complaints under review can be assigned"}), 400

    # 4. Validate request
    data = request.get_json()

    if not data or not data.get("officer_id"):
        return jsonify({"message": "Officer ID is required"}), 400

    officer_id = data["officer_id"]

    # 5. Verify officer membership
    officer_membership = OrganizationMember.query.filter_by(
        user_id=officer_id, organization_id=organization_id, role="officer"
    ).first()

    if not officer_membership:
        return jsonify({"message": "Officer is not a member of this organization"}), 404

    # 6. Prevent duplicate assignment
    existing_assignment = ComplaintAssignment.query.filter_by(
        complaint_id=complaint.id, officer_id=officer_id
    ).first()

    if existing_assignment:

        if complaint.status == "under_review":

            old_status = complaint.status
            complaint.status = "assigned"

            update = ComplaintUpdate(
                complaint_id=complaint.id,
                updated_by=current_user_id,
                old_status=old_status,
                new_status="assigned",
                comment="Existing assignment synchronized with complaint status",
            )

            db.session.add(update)

            audit = AuditLog(
                user_id=current_user_id,
                organization_id=organization_id,
                action="complaint_status_synchronized",
                entity_type="complaint",
                entity_id=complaint.id,
                details=f"Existing assignment synchronized for officer {officer_id}",
            )

            db.session.add(audit)
            db.session.commit()

            return (
                jsonify(
                    {
                        "message": "Existing assignment confirmed successfully",
                        "complaint_id": complaint.id,
                        "officer_id": officer_id,
                        "status": complaint.status,
                    }
                ),
                200,
            )

        return (
            jsonify({"message": "Complaint is already assigned to this officer"}),
            400,
        )

    # 7. Create assignment
    assignment = ComplaintAssignment(
        complaint_id=complaint.id, officer_id=officer_id, assigned_by=current_user_id
    )

    old_status = complaint.status
    complaint.status = "assigned"

    db.session.add(assignment)

    # 8. Save complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="assigned",
        comment="Complaint assigned to an officer",
    )

    db.session.add(update)
    # Record assignment in audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_assigned",
        entity_type="complaint",
        entity_id=complaint.id,
        details=f"Complaint assigned to officer {officer_id}",
    )

    db.session.add(audit)

    # 9. Notify officer
    create_notification(
        officer_id, complaint.id, f"New complaint assigned to you: {complaint.title}"
    )

    db.session.commit()

    return (
        jsonify(
            {
                "message": "Complaint assigned successfully",
                "complaint_id": complaint.id,
                "officer_id": officer_id,
                "status": complaint.status,
            }
        ),
        200,
    )


# GET OFFICER'S ASSIGNED COMPLAINTS
@complaint_bp.route("/<organization_id>/my-assignments", methods=["GET"])
@jwt_required()
def get_my_assignments(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="officer"
    ).first()

    if not membership:
        return (
            jsonify(
                {"message": "Only organization officers can view assigned complaints"}
            ),
            403,
        )

    assignments = ComplaintAssignment.query.filter_by(officer_id=current_user_id).all()

    complaints = []

    for assignment in assignments:
        complaint = Complaint.query.filter_by(
            id=assignment.complaint_id, organization_id=organization_id
        ).first()

        if complaint:
            complaints.append(
                {
                    "id": complaint.id,
                    "title": complaint.title,
                    "description": complaint.description,
                    "category": complaint.category,
                    "priority": complaint.priority,
                    "status": complaint.status,
                }
            )

    return (
        jsonify(
            {
                "message": "Assigned complaints retrieved successfully",
                "complaints": complaints,
            }
        ),
        200,
    )


@complaint_bp.route("/<organization_id>/my", methods=["GET"])
@jwt_required()
def get_my_complaints(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "You are not a member of this organization"}), 403

    complaints = (
        Complaint.query.filter_by(
            organization_id=organization_id, reported_by=current_user_id
        )
        .order_by(Complaint.created_at.desc())
        .all()
    )

    complaint_list = []

    for c in complaints:
        feedback_exists = (
            Feedback.query.filter_by(complaint_id=c.id).first() is not None
        )

        complaint_list.append(
            {
                "id": c.id,
                "title": c.title,
                "description": c.description,
                "category": c.category,
                "priority": c.priority,
                "status": c.status,
                "created_at": c.created_at.isoformat(),
                "feedback_submitted": feedback_exists,
            }
        )

    return jsonify({"complaints": complaint_list}), 200


@complaint_bp.route("/<organization_id>/<complaint_id>/evidence", methods=["POST"])
@jwt_required()
def add_resolution_evidence(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    if "file" not in request.files:
        return jsonify({"message": "Evidence file is required"}), 400

    file = request.files["file"]

    if not file or not file.filename:
        return jsonify({"message": "Please select a file"}), 400

    allowed_extensions = {"png", "jpg", "jpeg", "pdf"}
    original_filename = secure_filename(file.filename)

    if "." not in original_filename:
        return jsonify({"message": "Invalid file format"}), 400

    extension = original_filename.rsplit(".", 1)[1].lower()

    if extension not in allowed_extensions:
        return (
            jsonify({"message": "Only PNG, JPG, JPEG and PDF files are allowed"}),
            400,
        )

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="officer"
    ).first()

    if not membership:
        return (
            jsonify({"message": "Only organization officers can upload evidence"}),
            403,
        )

    assignment = ComplaintAssignment.query.filter_by(
        complaint_id=complaint_id, officer_id=current_user_id
    ).first()

    if not assignment:
        return (
            jsonify({"message": "Only the assigned officer can upload evidence"}),
            403,
        )

    if complaint.status != "in_progress":
        return (
            jsonify(
                {"message": "Evidence can only be added to complaints in progress"}
            ),
            400,
        )

    file_content = file.read(5 * 1024 * 1024 + 1)

    if len(file_content) > 5 * 1024 * 1024:
        return jsonify({"message": "File size cannot exceed 5 MB"}), 400

    valid_file = False

    if extension == "png":
        valid_file = file_content.startswith(b"\x89PNG\r\n\x1a\n")

    elif extension in {"jpg", "jpeg"}:
        valid_file = file_content.startswith(b"\xff\xd8\xff")

    elif extension == "pdf":
        valid_file = file_content.startswith(b"%PDF-")

    if not valid_file:
        return (
            jsonify(
                {"message": "File content does not match the selected file format"}
            ),
            400,
        )

    mime_types = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "pdf": "application/pdf",
    }

    unique_filename = f"{uuid.uuid4().hex}.{extension}"

    storage_path = f"{organization_id}/{complaint_id}/{unique_filename}"

    bucket = current_app.config["SUPABASE_BUCKET"]
    supabase = current_app.supabase

    try:
        # Upload file to private Supabase Storage
        supabase.storage.from_(bucket).upload(
            storage_path,
            file_content,
            file_options={"content-type": mime_types[extension], "upsert": "false"},
        )

        evidence = ComplaintAttachment(
            complaint_id=complaint_id,
            uploaded_by=current_user_id,
            file_url=storage_path,
            attachment_type="resolution_evidence",
        )

        db.session.add(evidence)
        db.session.commit()

    except Exception:
        db.session.rollback()

        # Remove uploaded file if database saving fails
        try:
            supabase.storage.from_(bucket).remove([storage_path])
        except Exception:
            current_app.logger.exception("Could not clean up failed evidence upload")

        current_app.logger.exception("Resolution evidence upload failed")

        return jsonify({"message": "Evidence upload failed"}), 500

    return (
        jsonify(
            {
                "message": "Resolution evidence uploaded successfully",
                "evidence_id": evidence.id,
                "file_url": storage_path,
            }
        ),
        201,
    )


# GET RESOLUTION EVIDENCE
@complaint_bp.route("/<organization_id>/<complaint_id>/evidence", methods=["GET"])
@jwt_required()
def get_resolution_evidence(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "Access denied"}), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if membership.role == "resident":
        if str(complaint.reported_by) != str(current_user_id):
            return jsonify({"message": "Access denied"}), 403

    elif membership.role == "officer":
        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id, officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({"message": "Access denied"}), 403

    elif membership.role != "admin":
        return jsonify({"message": "Access denied"}), 403

    evidence_list = (
        ComplaintAttachment.query.filter_by(
            complaint_id=complaint_id, attachment_type="resolution_evidence"
        )
        .order_by(ComplaintAttachment.uploaded_at.desc())
        .all()
    )

    return (
        jsonify(
            {
                "message": "Resolution evidence retrieved successfully",
                "total_evidence": len(evidence_list),
                "evidence": [
                    {
                        "id": evidence.id,
                        "file_url": evidence.file_url,
                        "uploaded_by": evidence.uploaded_by,
                        "uploaded_at": evidence.uploaded_at.isoformat(),
                    }
                    for evidence in evidence_list
                ],
            }
        ),
        200,
    )


@complaint_bp.route(
    "/<organization_id>/<complaint_id>/evidence/<evidence_id>/file", methods=["GET"]
)
@jwt_required()
def view_resolution_evidence(organization_id, complaint_id, evidence_id):
    from io import BytesIO
    from flask import send_file
    import mimetypes

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "Access denied"}), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if membership.role == "resident":
        if str(complaint.reported_by) != str(current_user_id):
            return jsonify({"message": "Access denied"}), 403

    elif membership.role == "officer":
        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id, officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({"message": "Access denied"}), 403

    elif membership.role != "admin":
        return jsonify({"message": "Access denied"}), 403

    evidence = ComplaintAttachment.query.filter_by(
        id=evidence_id, complaint_id=complaint_id, attachment_type="resolution_evidence"
    ).first()

    if not evidence:
        return jsonify({"message": "Evidence not found"}), 404

    try:
        bucket = current_app.config["SUPABASE_BUCKET"]

        file_content = current_app.supabase.storage.from_(bucket).download(
            evidence.file_url
        )

        filename = os.path.basename(evidence.file_url)
        mime_type = mimetypes.guess_type(filename)[0]

        if not mime_type:
            mime_type = "application/octet-stream"

        return send_file(
            BytesIO(file_content),
            mimetype=mime_type,
            download_name=filename,
            as_attachment=False,
        )

    except Exception:
        current_app.logger.exception(
            "Failed to retrieve evidence from Supabase Storage"
        )
        return jsonify({"message": "Unable to retrieve evidence file"}), 404


# Resident confirms that the complaint has been resolved
@complaint_bp.route("/<organization_id>/<complaint_id>/confirm", methods=["POST"])
@jwt_required()
def confirm_resolution(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return (
            jsonify(
                {
                    "message": "Only the person who reported this complaint can confirm it"
                }
            ),
            403,
        )

    if complaint.status != "resolved":
        return (
            jsonify({"message": "Complaint must be resolved before confirmation"}),
            400,
        )

    old_status = complaint.status
    complaint.status = "closed"

    # Notify resident
    create_notification(
        current_user_id, complaint.id, "Your complaint has been successfully closed."
    )

    # Record complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="closed",
        comment="Resident confirmed the resolution",
    )

    db.session.add(update)

    # Create audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_closed",
        entity_type="complaint",
        entity_id=complaint.id,
        details="Resident confirmed resolution and closed the complaint",
    )

    db.session.add(audit)

    db.session.commit()

    return (
        jsonify(
            {"message": "Complaint closed successfully", "new_status": complaint.status}
        ),
        200,
    )


# Resident submits feedback after resolution
@complaint_bp.route("/<organization_id>/<complaint_id>/feedback", methods=["POST"])
@jwt_required()
def submit_feedback(organization_id, complaint_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return (
            jsonify(
                {
                    "message": "Only the person who reported this complaint can submit feedback"
                }
            ),
            403,
        )

    if complaint.status != "closed":
        return (
            jsonify(
                {"message": "Feedback can only be submitted after complaint closure"}
            ),
            400,
        )

    rating = data.get("rating")
    comment = data.get("comment")

    if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
        return jsonify({"message": "Rating must be between 1 and 5"}), 400

    if Feedback.query.filter_by(complaint_id=complaint_id).first():
        return jsonify({"message": "Feedback already submitted"}), 409

    feedback = Feedback(
        complaint_id=complaint_id,
        submitted_by=current_user_id,
        rating=rating,
        comment=comment,
    )

    db.session.add(feedback)
    db.session.commit()

    return (
        jsonify(
            {"message": "Feedback submitted successfully", "rating": feedback.rating}
        ),
        201,
    )


# Get logged-in user's notifications
@complaint_bp.route("/notifications", methods=["GET"])
@jwt_required()
def get_notifications():
    current_user_id = get_jwt_identity()

    notifications = (
        Notification.query.filter_by(user_id=current_user_id)
        .order_by(Notification.created_at.desc())
        .all()
    )

    return (
        jsonify(
            {
                "notifications": [
                    {
                        "id": n.id,
                        "complaint_id": n.complaint_id,
                        "message": n.message,
                        "is_read": n.is_read,
                        "created_at": n.created_at.isoformat(),
                    }
                    for n in notifications
                ]
            }
        ),
        200,
    )


# Mark a notification as read
@complaint_bp.route("/notifications/<notification_id>/read", methods=["PUT"])
@jwt_required()
def mark_notification_read(notification_id):
    current_user_id = get_jwt_identity()

    notification = Notification.query.filter_by(
        id=notification_id, user_id=current_user_id
    ).first()

    if not notification:
        return jsonify({"message": "Notification not found"}), 404

    notification.is_read = True
    db.session.commit()

    return jsonify({"message": "Notification marked as read"}), 200


# Mark all notifications as read
@complaint_bp.route("/notifications/read-all", methods=["PUT"])
@jwt_required()
def mark_all_notifications_read():
    current_user_id = get_jwt_identity()

    Notification.query.filter_by(user_id=current_user_id, is_read=False).update(
        {"is_read": True}
    )

    db.session.commit()

    return jsonify({"message": "All notifications marked as read"}), 200


# Create an escalation rule
@complaint_bp.route("/<organization_id>/escalation-rules", methods=["POST"])
@jwt_required()
def create_escalation_rule(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can create escalation rules"}), 403

    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    priority = data.get("priority")
    deadline_hours = data.get("deadline_hours")

    if priority not in ["low", "medium", "high"]:
        return jsonify({"message": "Priority must be low, medium or high"}), 400

    if (
        not isinstance(deadline_hours, int)
        or isinstance(deadline_hours, bool)
        or deadline_hours <= 0
    ):
        return jsonify({"message": "Deadline must be a positive number of hours"}), 400

    rule = EscalationRule(
        organization_id=organization_id,
        priority=priority,
        deadline_hours=deadline_hours,
        is_active=True,
    )

    db.session.add(rule)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Escalation rule created successfully",
                "rule_id": rule.id,
                "priority": rule.priority,
                "deadline_hours": rule.deadline_hours,
            }
        ),
        201,
    )


# View escalation rules
@complaint_bp.route("/<organization_id>/escalation-rules", methods=["GET"])
@jwt_required()
def get_escalation_rules(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can view escalation rules"}), 403

    rules = EscalationRule.query.filter_by(organization_id=organization_id).all()

    return (
        jsonify(
            {
                "rules": [
                    {
                        "id": rule.id,
                        "priority": rule.priority,
                        "deadline_hours": rule.deadline_hours,
                        "is_active": rule.is_active,
                    }
                    for rule in rules
                ]
            }
        ),
        200,
    )


# Check and escalate overdue complaints
@complaint_bp.route("/<organization_id>/escalate-overdue", methods=["POST"])
@jwt_required()
def escalate_overdue_complaints(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can escalate complaints"}), 403

    rules = EscalationRule.query.filter_by(
        organization_id=organization_id, is_active=True
    ).all()

    complaints = Complaint.query.filter(
        Complaint.organization_id == organization_id,
        Complaint.status.in_(["submitted", "under_review", "assigned", "in_progress"]),
    ).all()

    escalated_count = 0

    for complaint in complaints:
        rule = next((r for r in rules if r.priority == complaint.priority), None)

        if not rule:
            continue

        deadline = complaint.created_at + timedelta(hours=rule.deadline_hours)

        if deadline <= deadline_now():
            old_status = complaint.status
            complaint.status = "escalated"

            update = ComplaintUpdate(
                complaint_id=complaint.id,
                updated_by=current_user_id,
                old_status=old_status,
                new_status="escalated",
                comment="Automatically escalated because the complaint exceeded its deadline",
            )

            db.session.add(update)

            admins = OrganizationMember.query.filter_by(
                organization_id=organization_id, role="admin"
            ).all()

            for admin in admins:
                create_notification(
                    admin.user_id,
                    complaint.id,
                    f"Overdue complaint escalated: {complaint.title}",
                )

            escalated_count += 1

    db.session.commit()

    return (
        jsonify(
            {
                "message": "Overdue complaint check completed",
                "escalated_count": escalated_count,
            }
        ),
        200,
    )


def deadline_now():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc)


@complaint_bp.route("/<organization_id>/<complaint_id>/reopen", methods=["POST"])
@jwt_required()
def reopen_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id, organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "Only the complaint reporter can reopen it"}), 403

    if complaint.status != "closed":
        return jsonify({"message": "Only closed complaints can be reopened"}), 400

    old_status = complaint.status
    complaint.status = "reopened"

    # Create complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="reopened",
        comment="Resident reported that the issue is still unresolved",
    )

    db.session.add(update)

    # Notify organization admins
    admins = OrganizationMember.query.filter_by(
        organization_id=organization_id, role="admin"
    ).all()

    for admin in admins:
        create_notification(
            admin.user_id, complaint.id, f"Complaint reopened: {complaint.title}"
        )

    # Create audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_reopened",
        entity_type="complaint",
        entity_id=complaint.id,
        details="Resident reopened the complaint because the issue was unresolved",
    )

    db.session.add(audit)

    db.session.commit()

    return (
        jsonify(
            {
                "message": "Complaint reopened successfully",
                "new_status": complaint.status,
            }
        ),
        200,
    )


# Organization admin dashboard statistics
@complaint_bp.route("/<organization_id>/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard_stats(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can view dashboard statistics"}), 403

    total_complaints = Complaint.query.filter_by(
        organization_id=organization_id
    ).count()

    statuses = [
        "submitted",
        "under_review",
        "assigned",
        "in_progress",
        "resolved",
        "closed",
        "reopened",
        "escalated",
    ]

    status_counts = {}

    for status in statuses:
        status_counts[status] = Complaint.query.filter_by(
            organization_id=organization_id, status=status
        ).count()

    priority_counts = {}

    for priority in ["low", "medium", "high"]:
        priority_counts[priority] = Complaint.query.filter_by(
            organization_id=organization_id, priority=priority
        ).count()

    return (
        jsonify(
            {
                "total_complaints": total_complaints,
                "status_counts": status_counts,
                "priority_counts": priority_counts,
            }
        ),
        200,
    )


@complaint_bp.route("/<organization_id>/search", methods=["GET"])
@jwt_required()
def search_complaints(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can search all complaints"}), 403

    # Get search filters
    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")

    # Validate status
    valid_statuses = [
        "submitted",
        "under_review",
        "assigned",
        "in_progress",
        "resolved",
        "closed",
        "reopened",
        "escalated",
    ]

    if status and status not in valid_statuses:
        return jsonify({"message": "Invalid complaint status"}), 400

    # Validate priority
    valid_priorities = ["low", "medium", "high"]

    if priority and priority not in valid_priorities:
        return jsonify({"message": "Invalid priority"}), 400

    # Base organization query
    query = Complaint.query.filter_by(organization_id=organization_id)

    # Search title and description
    if keyword:
        query = query.filter(
            db.or_(
                Complaint.title.ilike(f"%{keyword}%"),
                Complaint.description.ilike(f"%{keyword}%"),
            )
        )

    # Apply filters
    if status:
        query = query.filter_by(status=status)

    if priority:
        query = query.filter_by(priority=priority)

    if category:
        query = query.filter(Complaint.category.ilike(category))

    # Pagination
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    if page < 1 or per_page < 1:
        return jsonify({"message": "Page and per_page must be at least 1"}), 400

    per_page = min(per_page, 100)

    pagination = query.order_by(Complaint.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    complaints = pagination.items

    return (
        jsonify(
            {
                "message": "Complaints searched successfully",
                "count": pagination.total,
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev,
                "complaints": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "description": c.description,
                        "category": c.category,
                        "priority": c.priority,
                        "status": c.status,
                        "created_at": c.created_at.isoformat(),
                    }
                    for c in complaints
                ],
            }
        ),
        200,
    )


# GET ORGANIZATION AUDIT LOGS
@complaint_bp.route("/<organization_id>/audit-logs", methods=["GET"])
@jwt_required()
def get_audit_logs(organization_id):

    current_user_id = get_jwt_identity()

    # Check whether the user is an organization admin
    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id, organization_id=organization_id, role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only organization admins can view audit logs"}), 403

    # Retrieve audit logs for this organization
    logs = (
        AuditLog.query.filter_by(organization_id=organization_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )

    return (
        jsonify(
            {
                "message": "Audit logs retrieved successfully",
                "total_logs": len(logs),
                "audit_logs": [
                    {
                        "id": log.id,
                        "user_id": log.user_id,
                        "action": log.action,
                        "entity_type": log.entity_type,
                        "entity_id": log.entity_id,
                        "details": log.details,
                        "created_at": log.created_at.isoformat(),
                    }
                    for log in logs
                ],
            }
        ),
        200,
    )
