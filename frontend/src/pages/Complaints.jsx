
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

function Complaints({ organizationId }) {
    const [complaints, setComplaints] = useState([]);
    const [officers, setOfficers] = useState([]);

    const [search, setSearch] = useState("");
    const [statusFilter, setStatusFilter] = useState("all");

    const [selectedComplaint, setSelectedComplaint] = useState(null);
    const [history, setHistory] = useState([]);
    const [selectedOfficer, setSelectedOfficer] = useState("");

    const [loading, setLoading] = useState(true);
    const [detailsLoading, setDetailsLoading] = useState(false);
    const [assigning, setAssigning] = useState(false);
    const [updatingStatus, setUpdatingStatus] = useState(false);

    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    const getHeaders = () => ({
        Authorization: `Bearer ${localStorage.getItem("access_token")}`
    });

    const fetchData = async () => {
        try {
            const [complaintResponse, memberResponse] =
                await Promise.all([
                    api.get(
                        `/complaints/${organizationId}`,
                        { headers: getHeaders() }
                    ),
                    api.get(
                        `/organizations/${organizationId}/members`,
                        { headers: getHeaders() }
                    )
                ]);

            setComplaints(complaintResponse.data.complaints);

            setOfficers(
                memberResponse.data.members.filter(
                    (member) => member.role === "officer"
                )
            );
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load complaints"
            );
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (organizationId) {
            fetchData();
        }
    }, [organizationId]);

    const openComplaintDetails = async (complaintId) => {
        setDetailsLoading(true);
        setSelectedComplaint(null);
        setHistory([]);
        setMessage("");
        setError("");

        try {
            const [complaintResponse, historyResponse] =
                await Promise.all([
                    api.get(
                        `/complaints/${organizationId}/${complaintId}`,
                        { headers: getHeaders() }
                    ),
                    api.get(
                        `/complaints/${organizationId}/${complaintId}/history`,
                        { headers: getHeaders() }
                    )
                ]);

            setSelectedComplaint(complaintResponse.data.complaint);
            setHistory(historyResponse.data.history || []);
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load complaint details"
            );
        } finally {
            setDetailsLoading(false);
        }
    };

    const handleStatusUpdate = async () => {
        if (!selectedComplaint) {
            return;
        }

        setUpdatingStatus(true);
        setMessage("");
        setError("");

        try {
            const response = await api.put(
                `/complaints/${organizationId}/${selectedComplaint.id}/status`,
                {
                    status: "under_review",
                    comment: "Complaint reviewed by organization admin"
                },
                {
                    headers: getHeaders()
                }
            );

            const newStatus =
                response.data.new_status || "under_review";

            setSelectedComplaint((previous) => ({
                ...previous,
                status: newStatus
            }));

            setComplaints((previous) =>
                previous.map((complaint) =>
                    complaint.id === selectedComplaint.id
                        ? { ...complaint, status: newStatus }
                        : complaint
                )
            );

            setMessage(
                response.data.message ||
                "Complaint moved to Under Review successfully"
            );

            const historyResponse = await api.get(
                `/complaints/${organizationId}/${selectedComplaint.id}/history`,
                { headers: getHeaders() }
            );

            setHistory(historyResponse.data.history || []);
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to update complaint status"
            );
        } finally {
            setUpdatingStatus(false);
        }
    };

    const handleAssign = async () => {
        if (!selectedOfficer) {
            setMessage("Please select an officer.");
            return;
        }

        setAssigning(true);
        setMessage("");
        setError("");

        try {
            const response = await api.post(
                `/complaints/${organizationId}/${selectedComplaint.id}/assign`,
                {
                    officer_id: selectedOfficer
                },
                {
                    headers: getHeaders()
                }
            );

            const newStatus =
                response.data.status || "assigned";

            setMessage(response.data.message);

            setSelectedComplaint((previous) => ({
                ...previous,
                status: newStatus
            }));

            setComplaints((previous) =>
                previous.map((complaint) =>
                    complaint.id === selectedComplaint.id
                        ? { ...complaint, status: newStatus }
                        : complaint
                )
            );

            const historyResponse = await api.get(
                `/complaints/${organizationId}/${selectedComplaint.id}/history`,
                { headers: getHeaders() }
            );

            setHistory(historyResponse.data.history || []);
            setSelectedOfficer("");
        } catch (err) {
            setMessage(
                err.response?.data?.message ||
                "Unable to assign complaint"
            );
        } finally {
            setAssigning(false);
        }
    };

    const filteredComplaints = complaints.filter((complaint) => {
        const matchesSearch =
            complaint.title.toLowerCase().includes(search.toLowerCase()) ||
            complaint.category.toLowerCase().includes(search.toLowerCase());

        const matchesStatus =
            statusFilter === "all" ||
            complaint.status === statusFilter;

        return matchesSearch && matchesStatus;
    });

    if (loading) {
        return <p className="dashboard-message">Loading complaints...</p>;
    }

    if (detailsLoading) {
        return (
            <p className="dashboard-message">
                Loading complaint details...
            </p>
        );
    }

    if (error && !selectedComplaint) {
        return <p className="dashboard-error">{error}</p>;
    }

    if (selectedComplaint) {
        const canMoveToReview = [
            "submitted",
            "reopened",
            "escalated"
        ].includes(selectedComplaint.status);

        return (
            <div className="complaints-container">
                <button
                    className="back-button"
                    onClick={() => {
                        setSelectedComplaint(null);
                        setMessage("");
                        setError("");
                    }}
                >
                    ← Back to Complaints
                </button>

                {error && (
                    <p className="dashboard-error">{error}</p>
                )}

                {message && (
                    <p className="assignment-message">{message}</p>
                )}

                <div className="complaint-details-card">
                    <h1>{selectedComplaint.title}</h1>

                    <p className="detail-description">
                        {selectedComplaint.description}
                    </p>

                    <div className="detail-grid">
                        <div>
                            <span>Category</span>
                            <strong>{selectedComplaint.category}</strong>
                        </div>

                        <div>
                            <span>Priority</span>
                            <strong>{selectedComplaint.priority}</strong>
                        </div>

                        <div>
                            <span>Status</span>
                            <strong>
                                {selectedComplaint.status.replaceAll("_", " ")}
                            </strong>
                        </div>

                        <div>
                            <span>Reported By</span>
                            <strong>{selectedComplaint.reported_by}</strong>
                        </div>

                        <div>
                            <span>Created At</span>
                            <strong>
                                {new Date(
                                    selectedComplaint.created_at
                                ).toLocaleString()}
                            </strong>
                        </div>

                        <div>
                            <span>Complaint ID</span>
                            <strong className="detail-id">
                                {selectedComplaint.id}
                            </strong>
                        </div>
                    </div>
                </div>

                {canMoveToReview && (
                    <div className="assignment-card">
                        <h2>Review Complaint</h2>

                        <p>
                            Review this complaint before assigning it to an officer.
                        </p>

                        <button
                            className="assign-button"
                            onClick={handleStatusUpdate}
                            disabled={updatingStatus}
                        >
                            {updatingStatus
                                ? "Updating..."
                                : "Move to Under Review"}
                        </button>
                    </div>
                )}

                {selectedComplaint.status === "under_review" && (
                    <div className="assignment-card">
                        <h2>Assign Complaint to Officer</h2>

                        {officers.length > 0 ? (
                            <>
                                <select
                                    value={selectedOfficer}
                                    onChange={(e) =>
                                        setSelectedOfficer(e.target.value)
                                    }
                                >
                                    <option value="">
                                        Select an officer
                                    </option>

                                    {officers.map((officer) => (
                                        <option
                                            key={officer.user_id}
                                            value={officer.user_id}
                                        >
                                            {officer.full_name} ({officer.email})
                                        </option>
                                    ))}
                                </select>

                                <button
                                    className="assign-button"
                                    onClick={handleAssign}
                                    disabled={assigning || !selectedOfficer}
                                >
                                    {assigning ? "Assigning..." : "Assign Officer"}
                                </button>
                            </>
                        ) : (
                            <p>No officers are available in this organization.</p>
                        )}
                    </div>
                )}

                <div className="history-card">
                    <h2>Complaint Status History</h2>

                    {history.length > 0 ? (
                        <div className="history-list">
                            {history.map((item, index) => (
                                <div className="history-item" key={index}>
                                    <div className="history-marker" />

                                    <div>
                                        <h3>
                                            {item.old_status
                                                ? item.old_status.replaceAll("_", " ")
                                                : "Created"}
                                            {" → "}
                                            {item.new_status.replaceAll("_", " ")}
                                        </h3>

                                        <p>
                                            {new Date(
                                                item.created_at
                                            ).toLocaleString()}
                                        </p>

                                        <p>
                                            Updated by: {item.updated_by}
                                        </p>

                                        {item.comment && (
                                            <p className="history-comment">
                                                {item.comment}
                                            </p>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <p>No status history available.</p>
                    )}
                </div>
            </div>
        );
    }

    return (
        <div className="complaints-container">
            <h1>Manage Complaints</h1>

            <p className="complaints-subtitle">
                View and monitor complaints submitted by residents.
            </p>

            <div className="complaints-controls">
                <input
                    type="text"
                    placeholder="Search by title or category..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                />

                <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                >
                    <option value="all">All Statuses</option>
                    <option value="submitted">Submitted</option>
                    <option value="under_review">Under Review</option>
                    <option value="assigned">Assigned</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                    <option value="reopened">Reopened</option>
                    <option value="escalated">Escalated</option>
                </select>
            </div>

            <div className="complaints-table-wrapper">
                <table className="complaints-table">
                    <thead>
                        <tr>
                            <th>Complaint</th>
                            <th>Category</th>
                            <th>Priority</th>
                            <th>Status</th>
                            <th>Date</th>
                        </tr>
                    </thead>

                    <tbody>
                        {filteredComplaints.length > 0 ? (
                            filteredComplaints.map((complaint) => (
                                <tr
                                    key={complaint.id}
                                    className="clickable-row"
                                    onClick={() =>
                                        openComplaintDetails(complaint.id)
                                    }
                                >
                                    <td>
                                        <strong>{complaint.title}</strong>
                                        <p>{complaint.description}</p>
                                    </td>

                                    <td>{complaint.category}</td>

                                    <td>
                                        <span className={`priority-label priority-${complaint.priority.toLowerCase()}`}>
                                            {complaint.priority}
                                        </span>
                                    </td>

                                    <td>
                                        <span className={`status-label status-${complaint.status}`}>
                                            {complaint.status.replaceAll("_", " ")}
                                        </span>
                                    </td>

                                    <td>
                                        {new Date(
                                            complaint.created_at
                                        ).toLocaleDateString()}
                                    </td>
                                </tr>
                            ))
                        ) : (
                            <tr>
                                <td colSpan="5" className="empty-message">
                                    No complaints found.
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            <p className="complaints-count">
                Showing {filteredComplaints.length} of {complaints.length} complaints
            </p>
        </div>
    );
}

export default Complaints;
