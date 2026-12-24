
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

function ResidentDashboard({ onLogout, organizationId }) {
    const [complaints, setComplaints] = useState([]);
    const [history, setHistory] = useState({});
    const [evidence, setEvidence] = useState({});
    const [notifications, setNotifications] = useState([]);

    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [category, setCategory] = useState("Electrical");

    const [ratings, setRatings] = useState({});
    const [comments, setComments] = useState({});
    const [feedbackSubmitted, setFeedbackSubmitted] = useState({});

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    const token = localStorage.getItem("access_token");

    const authHeaders = {
        Authorization: `Bearer ${token}`
    };

    const viewEvidence = async (complaintId, evidenceId) => {
        const previewWindow = window.open("", "_blank");

        if (!previewWindow) {
            setError("Please allow pop-ups to view evidence.");
            return;
        }

        try {
            setError("");

            const response = await api.get(
                `/complaints/${organizationId}/${complaintId}/evidence/${evidenceId}/file`,
                {
                    headers: authHeaders,
                    responseType: "blob"
                }
            );

            const fileURL = URL.createObjectURL(response.data);
            previewWindow.location.href = fileURL;

            setTimeout(() => {
                URL.revokeObjectURL(fileURL);
            }, 60000);

        } catch (err) {
            console.error("Evidence viewing error:", err);

            let errorMessage = "Unable to view evidence";

            if (err.response?.data instanceof Blob) {
                const errorText = await err.response.data.text();

                try {
                    const errorData = JSON.parse(errorText);
                    errorMessage = errorData.message || errorMessage;
                } catch {
                    errorMessage = errorText || errorMessage;
                }
            } else {
                errorMessage =
                    err.response?.data?.message || errorMessage;
            }

            previewWindow.document.body.innerHTML = "";
            previewWindow.document.body.textContent = errorMessage;

            setError(errorMessage);
        }
    };

    const fetchNotifications = async () => {
        try {
            const response = await api.get(
                "/complaints/notifications",
                { headers: authHeaders }
            );

            setNotifications(response.data.notifications || []);
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load notifications"
            );
        }
    };

    const markNotificationRead = async (notificationId) => {
        try {
            await api.put(
                `/complaints/notifications/${notificationId}/read`,
                {},
                { headers: authHeaders }
            );

            setNotifications((previous) =>
                previous.map((notification) =>
                    notification.id === notificationId
                        ? { ...notification, is_read: true }
                        : notification
                )
            );
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to mark notification as read"
            );
        }
    };

    const markAllNotificationsRead = async () => {
        try {
            await api.put(
                "/complaints/notifications/read-all",
                {},
                { headers: authHeaders }
            );

            setNotifications((previous) =>
                previous.map((notification) => ({
                    ...notification,
                    is_read: true
                }))
            );

            setMessage("All notifications marked as read.");
            setError("");
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to mark all notifications as read"
            );
        }
    };

    const fetchComplaints = async () => {
        try {
            const response = await api.get(
                `/complaints/${organizationId}/my`,
                { headers: authHeaders }
            );

            const myComplaints = response.data.complaints || [];
            setComplaints(myComplaints);

            const submittedFeedback = {};

            myComplaints.forEach((complaint) => {
                submittedFeedback[complaint.id] = complaint.feedback_submitted;
            });

            setFeedbackSubmitted(submittedFeedback);

            const details = await Promise.all(
                myComplaints.map(async (complaint) => {
                    try {
                        const [historyResponse, evidenceResponse] =
                            await Promise.all([
                                api.get(
                                    `/complaints/${organizationId}/${complaint.id}/history`,
                                    { headers: authHeaders }
                                ),
                                api.get(
                                    `/complaints/${organizationId}/${complaint.id}/evidence`,
                                    { headers: authHeaders }
                                )
                            ]);

                        return {
                            id: complaint.id,
                            history: historyResponse.data.history || [],
                            evidence: evidenceResponse.data.evidence || []
                        };
                    } catch {
                        return {
                            id: complaint.id,
                            history: [],
                            evidence: []
                        };
                    }
                })
            );

            const historyData = {};
            const evidenceData = {};

            details.forEach((item) => {
                historyData[item.id] = item.history;
                evidenceData[item.id] = item.evidence;
            });

            setHistory(historyData);
            setEvidence(evidenceData);
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load your complaints"
            );
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (organizationId) {
            fetchComplaints();
            fetchNotifications();
        }
    }, [organizationId]);

    const submitComplaint = async (e) => {
        e.preventDefault();
        setError("");
        setMessage("");

        try {
            await api.post(
                `/complaints/${organizationId}`,
                { title, description, category },
                { headers: authHeaders }
            );

            setTitle("");
            setDescription("");
            setCategory("Electrical");

            setMessage("Complaint submitted successfully.");

            await fetchComplaints();
            await fetchNotifications();
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to submit complaint"
            );
        }
    };

    const performAction = async (complaintId, action, successMessage) => {
        setError("");
        setMessage("");

        try {
            await api.post(
                `/complaints/${organizationId}/${complaintId}/${action}`,
                {},
                { headers: authHeaders }
            );

            setMessage(successMessage);
            await fetchComplaints();
            await fetchNotifications();
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to complete the action"
            );
        }
    };

    const editComplaint = async (complaint) => {
        const title = window.prompt("Enter complaint title:", complaint.title);
        if (title === null) return;

        const description = window.prompt(
            "Enter complaint description:",
            complaint.description || ""
        );
        if (description === null) return;

        const category = window.prompt(
            "Enter complaint category:",
            complaint.category
        );
        if (category === null) return;

        try {
            await api.put(
                `/complaints/${organizationId}/${complaint.id}`,
                { title, description, category },
                { headers: authHeaders }
            );

            setMessage("Complaint updated successfully.");
            await fetchComplaints();
        } catch (err) {
            setError(
                err.response?.data?.message || "Unable to update complaint"
            );
        }
    };

    const cancelComplaint = async (complaintId) => {
        if (!window.confirm("Are you sure you want to cancel this complaint?")) {
            return;
        }

        setError("");
        setMessage("");

        try {
            await api.delete(
                `/complaints/${organizationId}/${complaintId}`,
                { headers: authHeaders }
            );

            setMessage("Complaint cancelled successfully.");
            await fetchComplaints();
        } catch (err) {
            setError(
                err.response?.data?.message || "Unable to cancel complaint"
            );
        }
    };

    const submitFeedback = async (complaintId) => {
        setError("");
        setMessage("");

        try {
            await api.post(
                `/complaints/${organizationId}/${complaintId}/feedback`,
                {
                    rating: Number(ratings[complaintId] || 5),
                    comment: comments[complaintId] || ""
                },
                { headers: authHeaders }
            );

            setFeedbackSubmitted((previous) => ({
                ...previous,
                [complaintId]: true
            }));

            setMessage("Thank you! Your feedback was submitted.");
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to submit feedback"
            );
        }
    };

    const unreadCount = notifications.filter(
        (notification) => !notification.is_read
    ).length;

    return (
        <div className="resident-dashboard">
            <header className="resident-header">
                <div>
                    <h1>CivicFix</h1>
                    <p>Resident Dashboard</p>
                </div>

                <button onClick={onLogout}>Logout</button>
            </header>

            {error && <p className="resident-error">{error}</p>}
            {message && <p className="resident-success">{message}</p>}

            <section className="resident-summary">
                <div className="resident-summary-card">
                    <h3>Total Complaints</h3>
                    <h2>{complaints.length}</h2>
                </div>

                <div className="resident-summary-card">
                    <h3>Open Complaints</h3>
                    <h2>
                        {complaints.filter(
                            (c) => c.status !== "closed"
                        ).length}
                    </h2>
                </div>

                <div className="resident-summary-card">
                    <h3>Closed Complaints</h3>
                    <h2>
                        {complaints.filter(
                            (c) => c.status === "closed"
                        ).length}
                    </h2>
                </div>
            </section>

            <section className="resident-form-section">
                <h2>Notifications ({unreadCount} unread)</h2>

                {unreadCount > 0 && (
                    <button
                        className="resident-action-button"
                        onClick={markAllNotificationsRead}
                    >
                        Mark All as Read
                    </button>
                )}

                {notifications.length === 0 && (
                    <p>No notifications yet.</p>
                )}

                <div className="resident-notifications">
                    {notifications.map((notification) => (
                        <div
                            key={notification.id}
                            className="resident-complaint-card"
                        >
                            <p>{notification.message}</p>

                            <small>
                                {new Date(
                                    notification.created_at
                                ).toLocaleString()}
                            </small>

                            <p>
                                <strong>
                                    {notification.is_read ? "Read" : "Unread"}
                                </strong>
                            </p>

                            {!notification.is_read && (
                                <button
                                    className="resident-action-button"
                                    onClick={() =>
                                        markNotificationRead(notification.id)
                                    }
                                >
                                    Mark as Read
                                </button>
                            )}
                        </div>
                    ))}
                </div>
            </section>

            <section className="resident-form-section">
                <h2>Submit a New Complaint</h2>

                <form onSubmit={submitComplaint}>
                    <input
                        type="text"
                        placeholder="Complaint title"
                        value={title}
                        maxLength={200}
                        onChange={(e) => setTitle(e.target.value)}
                        required
                    />

                    <textarea
                        placeholder="Describe your issue..."
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        rows="4"
                        required
                    />

                    <select
                        value={category}
                        onChange={(e) => setCategory(e.target.value)}
                    >
                        <option value="Electrical">Electrical</option>
                        <option value="Plumbing">Plumbing</option>
                        <option value="Water Supply">Water Supply</option>
                        <option value="Lift">Lift</option>
                        <option value="Sanitation">Sanitation</option>
                        <option value="Road">Road</option>
                        <option value="Street Light">Street Light</option>
                        <option value="Other">Other</option>
                    </select>

                    <button type="submit">Submit Complaint</button>
                </form>
            </section>

            <section className="resident-complaints-section">
                <h2>My Complaints</h2>

                {loading && <p>Loading your complaints...</p>}

                {!loading && complaints.length === 0 && (
                    <p>You haven't submitted any complaints yet.</p>
                )}

                {!loading && complaints.length > 0 && (
                    <div className="resident-complaint-list">
                        {complaints.map((complaint) => (
                            <div
                                className="resident-complaint-card"
                                key={complaint.id}
                            >
                                <h3>{complaint.title}</h3>

                                {complaint.status === "submitted" && (
                                    <div className="resident-complaint-actions">
                                        <button
                                            className="resident-action-button"
                                            onClick={() => editComplaint(complaint)}
                                        >
                                            Edit Complaint
                                        </button>

                                        <button
                                            className="resident-action-button resident-cancel-button"
                                            onClick={() => cancelComplaint(complaint.id)}
                                        >
                                            Cancel Complaint
                                        </button>
                                    </div>
                                )}

                                <div className="resident-complaint-info">
                                    <span>Category: {complaint.category}</span>
                                    <span>Priority: {complaint.priority}</span>
                                    <span>
                                        Status: {complaint.status.replaceAll("_", " ")}
                                    </span>
                                    <span>
                                        Submitted:{" "}
                                        {new Date(
                                            complaint.created_at
                                        ).toLocaleDateString()}
                                    </span>
                                </div>

                                <div className="resident-history">
                                    <h4>Complaint History</h4>

                                    {(history[complaint.id] || []).length === 0 && (
                                        <p>No history available yet.</p>
                                    )}

                                    {(history[complaint.id] || []).map(
                                        (item, index) => (
                                            <div
                                                className="resident-history-item"
                                                key={index}
                                            >
                                                <strong>
                                                    {item.new_status.replaceAll("_", " ")}
                                                </strong>
                                                <p>{item.comment}</p>
                                                <small>
                                                    {new Date(
                                                        item.created_at
                                                    ).toLocaleString()}
                                                </small>
                                            </div>
                                        )
                                    )}
                                </div>

                                {(evidence[complaint.id] || []).length > 0 && (

                                    <div className="resident-evidence">
                                        <h4>Resolution Evidence</h4>

                                        <div className="resident-evidence-list">
                                            {evidence[complaint.id].map((item) => (
                                                <button
                                                    key={item.id}
                                                    className="resident-action-button"
                                                    onClick={() =>
                                                        viewEvidence(complaint.id, item.id)
                                                    }
                                                >
                                                    View Uploaded Evidence
                                                </button>
                                            ))}
                                        </div>
                                    </div>

                                )}

                                {complaint.status === "resolved" && (
                                    <button
                                        className="resident-action-button"
                                        onClick={() =>
                                            performAction(
                                                complaint.id,
                                                "confirm",
                                                "Resolution confirmed. Complaint closed."
                                            )
                                        }
                                    >
                                        Confirm Resolution
                                    </button>
                                )}

                                {complaint.status === "closed" && (
                                    <div className="resident-feedback">
                                        <h4>Share Your Feedback</h4>

                                        {feedbackSubmitted[complaint.id] ? (
                                            <p>Feedback submitted. Thank you!</p>
                                        ) : (
                                            <>
                                                <label>Rating (1-5)</label>

                                                <select
                                                    value={ratings[complaint.id] || 5}
                                                    onChange={(e) =>
                                                        setRatings((previous) => ({
                                                            ...previous,
                                                            [complaint.id]: e.target.value
                                                        }))
                                                    }
                                                >
                                                    {[5, 4, 3, 2, 1].map((value) => (
                                                        <option
                                                            key={value}
                                                            value={value}
                                                        >
                                                            {value} Star{value > 1 ? "s" : ""}
                                                        </option>
                                                    ))}
                                                </select>

                                                <textarea
                                                    placeholder="Share your experience (optional)"
                                                    value={comments[complaint.id] || ""}
                                                    onChange={(e) =>
                                                        setComments((previous) => ({
                                                            ...previous,
                                                            [complaint.id]: e.target.value
                                                        }))
                                                    }
                                                    rows="2"
                                                />

                                                <button
                                                    className="resident-action-button"
                                                    onClick={() =>
                                                        submitFeedback(complaint.id)
                                                    }
                                                >
                                                    Submit Feedback
                                                </button>
                                            </>
                                        )}

                                        <button
                                            className="resident-reopen-button"
                                            onClick={() =>
                                                performAction(
                                                    complaint.id,
                                                    "reopen",
                                                    "Complaint reopened successfully."
                                                )
                                            }
                                        >
                                            Reopen Complaint
                                        </button>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </section>
        </div>
    );
}

export default ResidentDashboard;
