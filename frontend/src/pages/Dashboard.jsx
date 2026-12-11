
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

const organizationId = "eb5c2276-1ba4-4c95-ae3e-70f2db0523f1";

function Dashboard({ onLogout }) {
    const [dashboard, setDashboard] = useState(null);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchDashboard = async () => {
            try {
                const token = localStorage.getItem("access_token");

                const response = await api.get(
                    `/complaints/${organizationId}/dashboard`,
                    {
                        headers: {
                            Authorization: `Bearer ${token}`
                        }
                    }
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

        fetchDashboard();
    }, []);

    if (loading) {
        return <p className="dashboard-message">Loading dashboard...</p>;
    }

    if (error) {
        return <p className="dashboard-error">{error}</p>;
    }

    const statusCounts = dashboard.status_counts;
    const priorityCounts = dashboard.priority_counts;

    return (
        <div className="dashboard-container">
            <header className="dashboard-header">
                <div>
                    <h1>CivicFix Dashboard</h1>
                    <p>Complaint Management Overview</p>
                </div>

                <button
                    className="logout-button"
                    onClick={onLogout}
                >
                    Logout
                </button>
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
        </div>
    );
}

export default Dashboard;
