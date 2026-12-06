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


complaint_bp = Blueprint("complaint", __name__)

def create_notification(user_id, complaint_id, message):
    notification = Notification(
        user_id=user_id,
        complaint_id=complaint_id,
        message=message
    )
    db.session.add(notification)
    
# SUBMIT COMPLAINT
@complaint_bp.route("/<organization_id>", methods=["POST"])
@jwt_required()
def submit_complaint(organization_id):

    current_user_id = get_jwt_identity()

    # Check organization membership
    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({
            "message": "You are not a member of this organization"
        }), 403

    data = request.get_json()

    if not data:
        return jsonify({
            "message": "Request body is required"
        }), 400

    title = data.get("title")
    description = data.get("description")
    category = data.get("category")

    if not title or not description or not category:
        return jsonify({
            "message": "Title, description and category are required"
        }), 400

    complaint = Complaint(
        organization_id=organization_id,
        reported_by=current_user_id,
        title=title.strip(),
        description=description.strip(),
        category=category.strip()
    )

    db.session.add(complaint)
    db.session.flush()

    admins = OrganizationMember.query.filter_by(
        organization_id=organization_id,
        role="admin"
    ).all()

    for admin in admins:
        create_notification(
            admin.user_id,
            complaint.id,
            f"New complaint submitted: {complaint.title}"
        )

    db.session.commit()

    return jsonify({
        "message": "Complaint submitted successfully",
        "complaint": {
            "id": complaint.id,
            "title": complaint.title,
            "description": complaint.description,
            "category": complaint.category,
            "priority": complaint.priority,
            "status": complaint.status
        }
    }), 201


# GET ALL COMPLAINTS
@complaint_bp.route("/<organization_id>", methods=["GET"])
@jwt_required()
def get_complaints(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization admins can view all complaints"
        }), 403

    complaints = Complaint.query.filter_by(
        organization_id=organization_id
    ).order_by(Complaint.created_at.desc()).all()

    return jsonify({
        "message": "Complaints retrieved successfully",
        "complaints": [
            {
                "id": complaint.id,
                "title": complaint.title,
                "description": complaint.description,
                "category": complaint.category,
                "priority": complaint.priority,
                "status": complaint.status,
                "reported_by": complaint.reported_by,
                "created_at": complaint.created_at.isoformat()
            }
            for complaint in complaints
        ]
    }), 200


# GET COMPLAINT BY ID
@complaint_bp.route(
    "/<organization_id>/<complaint_id>",
    methods=["GET"]
)
@jwt_required()
def get_complaint_by_id(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({
            "message": "You are not a member of this organization"
        }), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    return jsonify({
        "message": "Complaint retrieved successfully",
        "complaint": {
            "id": complaint.id,
            "title": complaint.title,
            "description": complaint.description,
            "category": complaint.category,
            "priority": complaint.priority,
            "status": complaint.status,
            "reported_by": complaint.reported_by,
            "created_at": complaint.created_at.isoformat()
        }
    }), 200


# UPDATE COMPLAINT STATUS
@complaint_bp.route(
    "/<organization_id>/<complaint_id>/status",
    methods=["PUT"]
)
@jwt_required()
def update_complaint_status(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter(
        OrganizationMember.user_id == current_user_id,
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.role.in_(["admin", "officer"])
    ).first()

    if not membership:
        return jsonify({
            "message": "Only admins and officers can update complaint status"
        }), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    data = request.get_json()

    if not data or not data.get("status"):
        return jsonify({
            "message": "New status is required"
        }), 400

    new_status = data.get("status")

    allowed_transitions = {
        "submitted": ["under_review"],
        "under_review": ["in_progress"],
        "in_progress": ["resolved"],
        "assigned": ["in_progress"]
    }

    if new_status not in allowed_transitions.get(
        complaint.status, []
    ):
        return jsonify({
            "message": "Invalid status transition"
        }), 400

    old_status = complaint.status

    complaint.status = new_status
    
    create_notification(
    complaint.reported_by,
    complaint.id,
    f"Your complaint status changed to: {new_status}")

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status=new_status,
        comment=data.get("comment")
    )

    db.session.add(update)
    db.session.commit()

    return jsonify({
        "message": "Complaint status updated successfully",
        "old_status": old_status,
        "new_status": new_status
    }), 200


# GET COMPLAINT HISTORY
@complaint_bp.route(
    "/<organization_id>/<complaint_id>/history",
    methods=["GET"]
)
@jwt_required()
def get_complaint_history(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({
            "message": "You are not a member of this organization"
        }), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    updates = ComplaintUpdate.query.filter_by(
        complaint_id=complaint_id
    ).order_by(ComplaintUpdate.created_at.asc()).all()

    return jsonify({
        "message": "Complaint history retrieved successfully",
        "history": [
            {
                "old_status": update.old_status,
                "new_status": update.new_status,
                "updated_by": update.updated_by,
                "comment": update.comment,
                "created_at": update.created_at.isoformat()
            }
            for update in updates
        ]
    }), 200


# ASSIGN COMPLAINT TO OFFICER
@complaint_bp.route(
    "/<organization_id>/<complaint_id>/assign",
    methods=["POST"]
)
@jwt_required()
def assign_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not admin:
        return jsonify({
            "message": "Only organization admins can assign complaints"
        }), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    data = request.get_json()

    if not data or not data.get("officer_id"):
        return jsonify({
            "message": "Officer ID is required"
        }), 400

    officer_id = data.get("officer_id")

    officer_membership = OrganizationMember.query.filter_by(
        user_id=officer_id,
        organization_id=organization_id,
        role="officer"
    ).first()

    if not officer_membership:
        return jsonify({
            "message": "Officer is not a member of this organization"
        }), 404

    assignment = ComplaintAssignment(
        complaint_id=complaint.id,
        officer_id=officer_id,
        assigned_by=current_user_id
    )

    complaint.status = "assigned"

    db.session.add(assignment)
    
    create_notification(
    officer_id,
    complaint.id,
    f"New complaint assigned to you: {complaint.title}")

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status="under_review",
        new_status="assigned",
        comment="Complaint assigned to an officer"
    )

    db.session.add(update)
    db.session.commit()

    return jsonify({
        "message": "Complaint assigned successfully",
        "complaint_id": complaint.id,
        "officer_id": officer_id,
        "status": complaint.status
    }), 200


# GET OFFICER'S ASSIGNED COMPLAINTS
@complaint_bp.route(
    "/<organization_id>/my-assignments",
    methods=["GET"]
)
@jwt_required()
def get_my_assignments(organization_id):

    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="officer"
    ).first()

    if not membership:
        return jsonify({
            "message": "Only organization officers can view assigned complaints"
        }), 403

    assignments = ComplaintAssignment.query.filter_by(
        officer_id=current_user_id
    ).all()

    complaints = []

    for assignment in assignments:
        complaint = Complaint.query.filter_by(
            id=assignment.complaint_id,
            organization_id=organization_id
        ).first()

        if complaint:
            complaints.append({
                "id": complaint.id,
                "title": complaint.title,
                "description": complaint.description,
                "category": complaint.category,
                "priority": complaint.priority,
                "status": complaint.status
            })

    return jsonify({
        "message": "Assigned complaints retrieved successfully",
        "complaints": complaints
    }), 200

@complaint_bp.route("/<organization_id>/my", methods=["GET"])
@jwt_required()
def get_my_complaints(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "You are not a member of this organization"}), 403

    complaints = Complaint.query.filter_by(
        organization_id=organization_id,
        reported_by=current_user_id
    ).order_by(Complaint.created_at.desc()).all()

    return jsonify({
        "complaints": [
            {
                "id": c.id,
                "title": c.title,
                "category": c.category,
                "priority": c.priority,
                "status": c.status,
                "created_at": c.created_at.isoformat()
            }
            for c in complaints
        ]
    }), 200
    
@complaint_bp.route("/<organization_id>/<complaint_id>/evidence", methods=["POST"])
@jwt_required()
def add_resolution_evidence(organization_id, complaint_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not data or not data.get("file_url"):
        return jsonify({"message": "Evidence file URL is required"}), 400

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    assignment = ComplaintAssignment.query.filter_by(
        complaint_id=complaint_id,
        officer_id=current_user_id
    ).first()

    if not assignment:
        return jsonify({"message": "Only the assigned officer can upload evidence"}), 403

    if complaint.status != "in_progress":
        return jsonify({"message": "Evidence can only be added to complaints in progress"}), 400

    evidence = ComplaintAttachment(
        complaint_id=complaint_id,
        uploaded_by=current_user_id,
        file_url=data["file_url"],
        attachment_type="resolution_evidence"
    )

    db.session.add(evidence)
    db.session.commit()

    return jsonify({
        "message": "Resolution evidence added successfully",
        "evidence_id": evidence.id
    }), 201
    
@complaint_bp.route("/<organization_id>/<complaint_id>/evidence", methods=["GET"])
@jwt_required()
def get_resolution_evidence(organization_id, complaint_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id
    ).first()

    if not membership:
        return jsonify({"message": "You are not a member of this organization"}), 403

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    evidence_list = ComplaintAttachment.query.filter_by(
        complaint_id=complaint_id,
        attachment_type="resolution_evidence"
    ).order_by(ComplaintAttachment.uploaded_at.desc()).all()

    return jsonify({
        "evidence": [
            {
                "id": e.id,
                "file_url": e.file_url,
                "uploaded_by": e.uploaded_by,
                "uploaded_at": e.uploaded_at.isoformat()
            }
            for e in evidence_list
        ]
    }), 200
    
    
# Resident confirms that the complaint has been resolved
@complaint_bp.route("/<organization_id>/<complaint_id>/confirm", methods=["POST"])
@jwt_required()
def confirm_resolution(organization_id, complaint_id):
    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "Only the person who reported this complaint can confirm it"}), 403

    if complaint.status != "resolved":
        return jsonify({"message": "Complaint must be resolved before confirmation"}), 400

    old_status = complaint.status
    complaint.status = "closed"
    
    create_notification(
    current_user_id,
    complaint.id,
    "Your complaint has been successfully closed.")
    
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="closed",
        comment="Resident confirmed the resolution"
    )

    db.session.add(update)
    db.session.commit()

    return jsonify({
        "message": "Complaint closed successfully",
        "new_status": complaint.status
    }), 200


# Resident submits feedback after resolution
@complaint_bp.route("/<organization_id>/<complaint_id>/feedback", methods=["POST"])
@jwt_required()
def submit_feedback(organization_id, complaint_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not data:
        return jsonify({"message": "Request body is required"}), 400

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "Only the person who reported this complaint can submit feedback"}), 403

    if complaint.status != "closed":
        return jsonify({"message": "Feedback can only be submitted after complaint closure"}), 400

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
        comment=comment
    )

    db.session.add(feedback)
    db.session.commit()

    return jsonify({
        "message": "Feedback submitted successfully",
        "rating": feedback.rating
    }), 201


# Get logged-in user's notifications
@complaint_bp.route("/notifications", methods=["GET"])
@jwt_required()
def get_notifications():
    current_user_id = get_jwt_identity()

    notifications = Notification.query.filter_by(
        user_id=current_user_id
    ).order_by(Notification.created_at.desc()).all()

    return jsonify({
        "notifications": [
            {
                "id": n.id,
                "complaint_id": n.complaint_id,
                "message": n.message,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat()
            }
            for n in notifications
        ]
    }), 200


# Mark a notification as read
@complaint_bp.route("/notifications/<notification_id>/read", methods=["PUT"])
@jwt_required()
def mark_notification_read(notification_id):
    current_user_id = get_jwt_identity()

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user_id
    ).first()

    if not notification:
        return jsonify({"message": "Notification not found"}), 404

    notification.is_read = True
    db.session.commit()

    return jsonify({
        "message": "Notification marked as read"
    }), 200
