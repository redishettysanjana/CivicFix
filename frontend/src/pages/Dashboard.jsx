
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

function Dashboard({ organizationId, onLogout }) {
    const [dashboard, setDashboard] = useState(null);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(true);

    const [joinRequests, setJoinRequests] = useState([]);
    const [requestsLoading, setRequestsLoading] = useState(true);
    const [requestError, setRequestError] = useState("");
    const [requestMessage, setRequestMessage] = useState("");
    const [selectedRoles, setSelectedRoles] = useState({});
    const [processingId, setProcessingId] = useState(null);

    const fetchDashboard = async () => {
        try {
            setLoading(true);
            setError("");

            const response = await api.get(
                `/complaints/${organizationId}/dashboard`
            );

            setDashboard(response.data);
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load dashboard"
            );
        } finally {
            setLoading(false);
        }
    };

    const fetchJoinRequests = async () => {
        try {
            setRequestsLoading(true);
            setRequestError("");

            const response = await api.get(
                `/organizations/${organizationId}/join-requests`
            );

            setJoinRequests(response.data.requests || []);
        } catch (err) {
            setRequestError(
                err.response?.data?.message ||
                "Unable to load join requests"
            );
        } finally {
            setRequestsLoading(false);
        }
    };

    useEffect(() => {
        if (organizationId) {
            fetchDashboard();
            fetchJoinRequests();
        }
    }, [organizationId]);

    const reviewRequest = async (requestId, status) => {
        try {
            setProcessingId(requestId);
            setRequestError("");
            setRequestMessage("");

            const payload = { status };

            if (status === "approved") {
                payload.role = selectedRoles[requestId] || "resident";
            }

            const response = await api.patch(
                `/organizations/${organizationId}/join-requests/${requestId}`,
                payload
            );

            setRequestMessage(response.data.message);
            await fetchJoinRequests();
        } catch (err) {
            setRequestError(
                err.response?.data?.message ||
                "Unable to process join request"
            );
        } finally {
            setProcessingId(null);
        }
    };

    if (loading) {
        return <p className="dashboard-message">Loading dashboard...</p>;
    }

    if (error) {
        return <p className="dashboard-error">{error}</p>;
    }

    if (!dashboard) {
        return <p className="dashboard-message">No dashboard data available.</p>;
    }

    const statusCounts = dashboard.status_counts || {};
    const priorityCounts = dashboard.priority_counts || {};

    return (
        <div className="dashboard-container">
            <header className="dashboard-header">
                <div>
                    <h1>CivicFix Dashboard</h1>
                    <p>Complaint Management Overview</p>
                </div>

                {onLogout && (
                    <button className="logout-button" onClick={onLogout}>
                        Logout
                    </button>
                )}
            </header>

            <section className="dashboard-summary">
                <div className="dashboard-card total-card">
                    <h3>Total Complaints</h3>
                    <h2>{dashboard.total_complaints}</h2>
                </div>

                <div className="dashboard-card">
                    <h3>Closed</h3>
                    <h2>{statusCounts.closed || 0}</h2>
                </div>

                <div className="dashboard-card">
                    <h3>Under Review</h3>
                    <h2>{statusCounts.under_review || 0}</h2>
                </div>

                <div className="dashboard-card">
                    <h3>Reopened</h3>
                    <h2>{statusCounts.reopened || 0}</h2>
                </div>
            </section>

            <section className="dashboard-details">
                <div className="dashboard-panel">
                    <h2>Complaints by Status</h2>

                    {Object.entries(statusCounts).map(([status, count]) => (
                        <div className="dashboard-stat" key={status}>
                            <span>{status.replaceAll("_", " ")}</span>
                            <strong>{count}</strong>
                        </div>
                    ))}
                </div>

                <div className="dashboard-panel">
                    <h2>Complaints by Priority</h2>

                    {Object.entries(priorityCounts).map(([priority, count]) => (
                        <div className="dashboard-stat" key={priority}>
                            <span>{priority}</span>
                            <strong>{count}</strong>
                        </div>
                    ))}
                </div>
            </section>

            <section className="dashboard-panel join-requests-panel">
                <h2>Pending Join Requests</h2>
                <p>Review users who want to join your organization.</p>

                {requestMessage && (
                    <p className="success-message">{requestMessage}</p>
                )}

                {requestError && (
                    <p className="dashboard-error">{requestError}</p>
                )}

                {requestsLoading ? (
                    <p className="dashboard-message">
                        Loading join requests...
                    </p>
                ) : joinRequests.length === 0 ? (
                    <p className="dashboard-message">
                        No pending join requests.
                    </p>
                ) : (
                    joinRequests.map((request) => (
                        <div className="dashboard-stat" key={request.request_id}>
                            <div>
                                <strong>{request.full_name}</strong>
                                <p>{request.email}</p>
                                <small>
                                    Requested:{" "}
                                    {request.requested_at
                                        ? new Date(request.requested_at).toLocaleString()
                                        : "Not available"}
                                </small>
                            </div>

                            <div className="join-request-actions">
                                <select
                                    value={selectedRoles[request.request_id] || "resident"}
                                    onChange={(e) =>
                                        setSelectedRoles((previous) => ({
                                            ...previous,
                                            [request.request_id]: e.target.value
                                        }))
                                    }
                                    disabled={processingId === request.request_id}
                                >
                                    <option value="resident">Resident</option>
                                    <option value="officer">Officer</option>
                                </select>

                                <button
                                    onClick={() =>
                                        reviewRequest(request.request_id, "approved")
                                    }
                                    disabled={processingId === request.request_id}
                                >
                                    {processingId === request.request_id
                                        ? "Processing..."
                                        : "Approve"}
                                </button>

                                <button
                                    onClick={() =>
                                        reviewRequest(request.request_id, "rejected")
                                    }
                                    disabled={processingId === request.request_id}
                                >
                                    Reject
                                </button>
                            </div>
                        </div>
                    ))
                )}
            </section>
        </div>
    );
}

export default Dashboard;