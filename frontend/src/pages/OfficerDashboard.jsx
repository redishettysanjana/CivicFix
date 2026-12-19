
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

function OfficerDashboard({ onLogout, organizationId }) {
    const [complaints, setComplaints] = useState([]);
    const [evidence, setEvidence] = useState({});
    const [selectedFiles, setSelectedFiles] = useState({});
    const [expandedComplaints, setExpandedComplaints] = useState({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [processingId, setProcessingId] = useState("");

    const token = localStorage.getItem("access_token");

    const authHeaders = {
        Authorization: `Bearer ${token}`
    };

    const fetchAssignments = async () => {
        try {
            const response = await api.get(
                `/complaints/${organizationId}/my-assignments`,
                { headers: authHeaders }
            );

            const assignedComplaints =
                response.data.complaints || [];

            setComplaints(assignedComplaints);

            const evidenceResults = await Promise.all(
                assignedComplaints.map(async (complaint) => {
                    try {
                        const result = await api.get(
                            `/complaints/${organizationId}/${complaint.id}/evidence`,
                            { headers: authHeaders }
                        );

                        return [
                            complaint.id,
                            result.data.evidence || []
                        ];
                    } catch {
                        return [complaint.id, []];
                    }
                })
            );

            setEvidence(
                Object.fromEntries(evidenceResults)
            );
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to load assigned complaints"
            );
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (organizationId) {
            fetchAssignments();
        }
    }, [organizationId]);

    const toggleComplaint = (complaintId) => {
        setExpandedComplaints((previous) => ({
            ...previous,
            [complaintId]: !previous[complaintId]
        }));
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
            previewWindow.close();

            setError(
                err.response?.data?.message ||
                "Unable to view evidence"
            );
        }
    };

    const updateStatus = async (complaint, newStatus) => {
        setProcessingId(complaint.id);
        setMessage("");
        setError("");

        try {
            await api.put(
                `/complaints/${organizationId}/${complaint.id}/status`,
                { status: newStatus },
                { headers: authHeaders }
            );

            setMessage(
                `Complaint status updated to ${newStatus.replaceAll("_", " ")}`
            );

            await fetchAssignments();
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to update complaint status"
            );
        } finally {
            setProcessingId("");
        }
    };

    const uploadEvidence = async (complaintId) => {
        const file = selectedFiles[complaintId];

        if (!file) {
            setError("Please select a file first");
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        setProcessingId(complaintId);
        setMessage("");
        setError("");

        try {
            await api.post(
                `/complaints/${organizationId}/${complaintId}/evidence`,
                formData,
                {
                    headers: {
                        Authorization: `Bearer ${token}`,
                        "Content-Type": "multipart/form-data"
                    }
                }
            );

            setMessage("Resolution evidence uploaded successfully");

            setSelectedFiles((previous) => ({
                ...previous,
                [complaintId]: null
            }));

            await fetchAssignments();
        } catch (err) {
            setError(
                err.response?.data?.message ||
                "Unable to upload evidence"
            );
        } finally {
            setProcessingId("");
        }
    };

    return (
        <div className="officer-dashboard">
            <header className="officer-header">
                <div>
                    <h1>CivicFix Officer Dashboard</h1>
                    <p>Manage your assigned complaints</p>
                </div>

                <button onClick={onLogout}>
                    Logout
                </button>
            </header>

            <section className="officer-summary">
                <div className="officer-summary-card">
                    <h3>Assigned Complaints</h3>
                    <h2>{complaints.length}</h2>
                </div>
            </section>

            <section className="officer-complaints">
                <h2>My Assigned Complaints</h2>

                {loading && (
                    <p>Loading assigned complaints...</p>
                )}

                {error && (
                    <p className="dashboard-error">{error}</p>
                )}

                {message && (
                    <p className="officer-success">{message}</p>
                )}

                {!loading && !error && complaints.length === 0 && (
                    <p>You don't have any assigned complaints yet.</p>
                )}

                {!loading && complaints.length > 0 && (
                    <div className="officer-complaint-list">
                        {complaints.map((complaint) => {
                            const complaintEvidence =
                                evidence[complaint.id] || [];

                            const isProcessing =
                                processingId === complaint.id;

                            const isExpanded =
                                expandedComplaints[complaint.id];

                            return (
                                <div
                                    className="officer-complaint-card"
                                    key={complaint.id}
                                >
                                    <h3>{complaint.title}</h3>

                                    <div className="officer-complaint-info">
                                        <span>
                                            Category: {complaint.category}
                                        </span>

                                        <span>
                                            Status: {complaint.status.replaceAll("_", " ")}
                                        </span>
                                    </div>

                                    <button
                                        className="officer-action-button"
                                        onClick={() =>
                                            toggleComplaint(complaint.id)
                                        }
                                    >
                                        {isExpanded
                                            ? "Hide Details"
                                            : "View Details"}
                                    </button>

                                    {isExpanded && (
                                        <div className="officer-complaint-details">
                                            <p>
                                                <strong>Description:</strong>
                                            </p>

                                            <p>{complaint.description}</p>

                                            <p>
                                                <strong>Priority:</strong>{" "}
                                                {complaint.priority}
                                            </p>

                                            {complaint.status === "assigned" && (
                                                <button
                                                    className="officer-action-button"
                                                    disabled={isProcessing}
                                                    onClick={() =>
                                                        updateStatus(
                                                            complaint,
                                                            "in_progress"
                                                        )
                                                    }
                                                >
                                                    Start Working
                                                </button>
                                            )}

                                            {complaint.status === "in_progress" && (
                                                <div className="officer-evidence-section">
                                                    <h4>Resolution Evidence</h4>

                                                    <input
                                                        type="file"
                                                        accept=".png,.jpg,.jpeg,.pdf"
                                                        onChange={(e) =>
                                                            setSelectedFiles((previous) => ({
                                                                ...previous,
                                                                [complaint.id]:
                                                                    e.target.files[0] || null
                                                            }))
                                                        }
                                                    />

                                                    <button
                                                        className="officer-action-button"
                                                        disabled={
                                                            isProcessing ||
                                                            !selectedFiles[complaint.id]
                                                        }
                                                        onClick={() =>
                                                            uploadEvidence(complaint.id)
                                                        }
                                                    >
                                                        Upload Evidence
                                                    </button>

                                                    <p>
                                                        Uploaded evidence: {complaintEvidence.length}
                                                    </p>

                                                    {complaintEvidence.map((item) => (
                                                        <div key={item.id}>
                                                            <button
                                                                className="officer-action-button"
                                                                onClick={() =>
                                                                    viewEvidence(
                                                                        complaint.id,
                                                                        item.id
                                                                    )
                                                                }
                                                            >
                                                                View Evidence
                                                            </button>
                                                        </div>
                                                    ))}

                                                    <button
                                                        className="officer-action-button"
                                                        disabled={
                                                            isProcessing ||
                                                            complaintEvidence.length === 0
                                                        }
                                                        onClick={() =>
                                                            updateStatus(
                                                                complaint,
                                                                "resolved"
                                                            )
                                                        }
                                                    >
                                                        Mark as Resolved
                                                    </button>
                                                </div>
                                            )}

                                            {complaint.status !== "assigned" &&
                                                complaint.status !== "in_progress" && (
                                                    <p className="officer-readonly">
                                                        No further actions available for this complaint.
                                                    </p>
                                                )}
                                        </div>
                                    )}

                                    {isProcessing && (
                                        <p>Processing...</p>
                                    )}
                                </div>
                            );
                        })}
                    </div>
                )}
            </section>
        </div>
    );
}

export default OfficerDashboard;