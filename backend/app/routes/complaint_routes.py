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

    # Get complaint details
    title = data.get("title")
    description = data.get("description")
    category = data.get("category")

    # Validate complaint details
    if not isinstance(title, str) or not title.strip():
        return jsonify({
            "message": "Valid title is required"
        }), 400

    if not isinstance(description, str) or not description.strip():
        return jsonify({
            "message": "Valid description is required"
        }), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "message": "Valid category is required"
        }), 400

    if len(title.strip()) > 200:
        return jsonify({
            "message": "Title cannot exceed 200 characters"
        }), 400

    if len(category.strip()) > 100:
        return jsonify({
            "message": "Category cannot exceed 100 characters"
        }), 400

    # Create complaint
    complaint = Complaint(
        organization_id=organization_id,
        reported_by=current_user_id,
        title=title.strip(),
        description=description.strip(),
        category=category.strip()
    )

    db.session.add(complaint)
    db.session.flush()

    # Notify organization admins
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

    # Create audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_created",
        entity_type="complaint",
        entity_id=complaint.id,
        details=f"New complaint created: {complaint.title}"
    )

    db.session.add(audit)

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

    # Check organization membership
    membership = OrganizationMember.query.filter(
        OrganizationMember.user_id == current_user_id,
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.role.in_(["admin", "officer"])
    ).first()

    if not membership:
        return jsonify({
            "message": "Only admins and officers can update complaint status"
        }), 403

    # Find complaint
    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    # Validate request
    data = request.get_json()

    if not data or not isinstance(data.get("status"), str):
        return jsonify({
            "message": "New status is required"
        }), 400

    new_status = data["status"].strip().lower()
    old_status = complaint.status

    # Allowed transitions for admins
    admin_transitions = {
        "submitted": ["under_review"],
        "reopened": ["under_review"],
        "escalated": ["under_review"]
    }

    # Allowed transitions for officers
    officer_transitions = {
        "assigned": ["in_progress"],
        "in_progress": ["resolved"]
    }

    # Check admin permissions
    if membership.role == "admin":

        if new_status not in admin_transitions.get(old_status, []):
            return jsonify({
                "message": "Admin cannot perform this status transition"
            }), 400

    # Check officer permissions
    elif membership.role == "officer":

        assignment = ComplaintAssignment.query.filter_by(
            complaint_id=complaint.id,
            officer_id=current_user_id
        ).first()

        if not assignment:
            return jsonify({
                "message": "You are not assigned to this complaint"
            }), 403

        if new_status not in officer_transitions.get(old_status, []):
            return jsonify({
                "message": "Invalid status transition for officer"
            }), 400

        # Require evidence before resolving
        if new_status == "resolved":

            evidence = ComplaintAttachment.query.filter_by(
                complaint_id=complaint.id,
                attachment_type="resolution_evidence"
            ).first()

            if not evidence:
                return jsonify({
                    "message": "Upload resolution evidence before resolving"
                }), 400

    # Update status
    complaint.status = new_status

    # Save complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status=new_status,
        comment=data.get("comment")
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
        details=f"Status changed from {old_status} to {new_status}"
    )

    db.session.add(audit)

    # Notify complaint reporter
    create_notification(
        complaint.reported_by,
        complaint.id,
        f"Your complaint status changed to: {new_status}"
    )

    # Notify complaint reporter
    create_notification(
        complaint.reported_by,
        complaint.id,
        f"Your complaint status changed to: {new_status}"
    )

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

@complaint_bp.route(
    "/<organization_id>/<complaint_id>/assign",
    methods=["POST"]
)
@jwt_required()
def assign_complaint(organization_id, complaint_id):

    current_user_id = get_jwt_identity()

    # 1. Check admin permission
    admin = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not admin:
        return jsonify({
            "message": "Only organization admins can assign complaints"
        }), 403

    # 2. Find complaint
    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({
            "message": "Complaint not found"
        }), 404

    # 3. Complaint must be under review
    if complaint.status != "under_review":
        return jsonify({
            "message": "Only complaints under review can be assigned"
        }), 400

    # 4. Validate request
    data = request.get_json()

    if not data or not data.get("officer_id"):
        return jsonify({
            "message": "Officer ID is required"
        }), 400

    officer_id = data["officer_id"]

    # 5. Verify officer membership
    officer_membership = OrganizationMember.query.filter_by(
        user_id=officer_id,
        organization_id=organization_id,
        role="officer"
    ).first()

    if not officer_membership:
        return jsonify({
            "message": "Officer is not a member of this organization"
        }), 404

    # 6. Prevent duplicate assignment
    existing_assignment = ComplaintAssignment.query.filter_by(
        complaint_id=complaint.id,
        officer_id=officer_id
    ).first()

    if existing_assignment:
        return jsonify({
            "message": "Complaint is already assigned to this officer"
        }), 400

    # 7. Create assignment
    assignment = ComplaintAssignment(
        complaint_id=complaint.id,
        officer_id=officer_id,
        assigned_by=current_user_id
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
        comment="Complaint assigned to an officer"
    )

    db.session.add(update)
        # Record assignment in audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_assigned",
        entity_type="complaint",
        entity_id=complaint.id,
        details=f"Complaint assigned to officer {officer_id}"
    )

    db.session.add(audit)
    
    # 9. Notify officer
    create_notification(
        officer_id,
        complaint.id,
        f"New complaint assigned to you: {complaint.title}"
    )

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
        return jsonify({
            "message": "Complaint not found"
        }), 404

    if complaint.reported_by != current_user_id:
        return jsonify({
            "message": "Only the person who reported this complaint can confirm it"
        }), 403

    if complaint.status != "resolved":
        return jsonify({
            "message": "Complaint must be resolved before confirmation"
        }), 400

    old_status = complaint.status
    complaint.status = "closed"

    # Notify resident
    create_notification(
        current_user_id,
        complaint.id,
        "Your complaint has been successfully closed."
    )

    # Record complaint history
    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="closed",
        comment="Resident confirmed the resolution"
    )

    db.session.add(update)

    # Create audit log
    audit = AuditLog(
        user_id=current_user_id,
        organization_id=organization_id,
        action="complaint_closed",
        entity_type="complaint",
        entity_id=complaint.id,
        details="Resident confirmed resolution and closed the complaint"
    )

    db.session.add(audit)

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


# Create an escalation rule
@complaint_bp.route("/<organization_id>/escalation-rules", methods=["POST"])
@jwt_required()
def create_escalation_rule(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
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

    if not isinstance(deadline_hours, int) or isinstance(deadline_hours, bool) or deadline_hours <= 0:
        return jsonify({"message": "Deadline must be a positive number of hours"}), 400

    rule = EscalationRule(
        organization_id=organization_id,
        priority=priority,
        deadline_hours=deadline_hours,
        is_active=True
    )

    db.session.add(rule)
    db.session.commit()

    return jsonify({
        "message": "Escalation rule created successfully",
        "rule_id": rule.id,
        "priority": rule.priority,
        "deadline_hours": rule.deadline_hours
    }), 201


# View escalation rules
@complaint_bp.route("/<organization_id>/escalation-rules", methods=["GET"])
@jwt_required()
def get_escalation_rules(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can view escalation rules"}), 403

    rules = EscalationRule.query.filter_by(
        organization_id=organization_id
    ).all()

    return jsonify({
        "rules": [
            {
                "id": rule.id,
                "priority": rule.priority,
                "deadline_hours": rule.deadline_hours,
                "is_active": rule.is_active
            }
            for rule in rules
        ]
    }), 200


# Check and escalate overdue complaints
@complaint_bp.route("/<organization_id>/escalate-overdue", methods=["POST"])
@jwt_required()
def escalate_overdue_complaints(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can escalate complaints"}), 403

    rules = EscalationRule.query.filter_by(
        organization_id=organization_id,
        is_active=True
    ).all()

    complaints = Complaint.query.filter(
        Complaint.organization_id == organization_id,
        Complaint.status.in_([
            "submitted", "under_review", "assigned", "in_progress"
        ])
    ).all()

    escalated_count = 0

    for complaint in complaints:
        rule = next(
            (r for r in rules if r.priority == complaint.priority),
            None
        )

        if not rule:
            continue

        deadline = complaint.created_at + timedelta(
            hours=rule.deadline_hours
        )

        if deadline <= deadline_now():
            old_status = complaint.status
            complaint.status = "escalated"

            update = ComplaintUpdate(
                complaint_id=complaint.id,
                updated_by=current_user_id,
                old_status=old_status,
                new_status="escalated",
                comment="Automatically escalated because the complaint exceeded its deadline"
            )

            db.session.add(update)

            admins = OrganizationMember.query.filter_by(
                organization_id=organization_id,
                role="admin"
            ).all()

            for admin in admins:
                create_notification(
                    admin.user_id,
                    complaint.id,
                    f"Overdue complaint escalated: {complaint.title}"
                )

            escalated_count += 1

    db.session.commit()

    return jsonify({
        "message": "Overdue complaint check completed",
        "escalated_count": escalated_count
    }), 200


def deadline_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


@complaint_bp.route("/<organization_id>/<complaint_id>/reopen", methods=["POST"])
@jwt_required()
def reopen_complaint(organization_id, complaint_id):
    current_user_id = get_jwt_identity()

    complaint = Complaint.query.filter_by(
        id=complaint_id,
        organization_id=organization_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.reported_by != current_user_id:
        return jsonify({"message": "Only the complaint reporter can reopen it"}), 403

    if complaint.status != "closed":
        return jsonify({"message": "Only closed complaints can be reopened"}), 400

    old_status = complaint.status
    complaint.status = "reopened"

    update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by=current_user_id,
        old_status=old_status,
        new_status="reopened",
        comment="Resident reported that the issue is still unresolved"
    )

    db.session.add(update)

    admins = OrganizationMember.query.filter_by(
        organization_id=organization_id,
        role="admin"
    ).all()

    for admin in admins:
        create_notification(
            admin.user_id,
            complaint.id,
            f"Complaint reopened: {complaint.title}"
        )

    db.session.commit()

    return jsonify({
        "message": "Complaint reopened successfully",
        "new_status": complaint.status
    }), 200


# Organization admin dashboard statistics
@complaint_bp.route("/<organization_id>/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard_stats(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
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
        "escalated"
    ]

    status_counts = {}

    for status in statuses:
        status_counts[status] = Complaint.query.filter_by(
            organization_id=organization_id,
            status=status
        ).count()

    priority_counts = {}

    for priority in ["low", "medium", "high"]:
        priority_counts[priority] = Complaint.query.filter_by(
            organization_id=organization_id,
            priority=priority
        ).count()

    return jsonify({
        "total_complaints": total_complaints,
        "status_counts": status_counts,
        "priority_counts": priority_counts
    }), 200


@complaint_bp.route("/<organization_id>/search", methods=["GET"])
@jwt_required()
def search_complaints(organization_id):
    current_user_id = get_jwt_identity()

    membership = OrganizationMember.query.filter_by(
        user_id=current_user_id,
        organization_id=organization_id,
        role="admin"
    ).first()

    if not membership:
        return jsonify({"message": "Only admins can search all complaints"}), 403

    query = Complaint.query.filter_by(
        organization_id=organization_id
    )

    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")

    if status:
        query = query.filter_by(status=status)

    if priority:
        query = query.filter_by(priority=priority)

    if category:
        query = query.filter_by(category=category)

    complaints = query.order_by(
        Complaint.created_at.desc()
    ).all()

    return jsonify({
        "count": len(complaints),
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
