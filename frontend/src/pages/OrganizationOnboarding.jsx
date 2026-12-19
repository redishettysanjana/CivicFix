
import { useEffect, useState } from "react";
import api from "../services/api";
import "../App.css";

function OrganizationOnboarding({ onComplete, onLogout }) {
    const [mode, setMode] = useState("");
    const [organizations, setOrganizations] = useState([]);
    const [organizationName, setOrganizationName] = useState("");
    const [organizationType, setOrganizationType] = useState("Housing Society");
    const [selectedOrganization, setSelectedOrganization] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        const fetchOrganizations = async () => {
            try {
                const response = await api.get("/organizations/");
                setOrganizations(response.data.organizations || []);
            } catch (error) {
                setMessage(
                    error.response?.data?.message ||
                    "Unable to load organizations."
                );
            }
        };

        fetchOrganizations();
    }, []);

    const handleCreateOrganization = async (e) => {
        e.preventDefault();
        setMessage("");
        setLoading(true);

        try {
            const response = await api.post("/organizations/register", {
                name: organizationName,
                organization_type: organizationType
            });

            onComplete(response.data.organization.id);
        } catch (error) {
            setMessage(
                error.response?.data?.message ||
                "Unable to create organization."
            );
        } finally {
            setLoading(false);
        }
    };

    const handleJoinOrganization = async (e) => {
        e.preventDefault();
        setMessage("");
        setLoading(true);

        try {
            const response = await api.post(
                `/organizations/${selectedOrganization}/join-requests`
            );

            setMessage(
                response.data.message ||
                "Join request submitted successfully. Wait for admin approval."
            );
        } catch (error) {
            setMessage(
                error.response?.data?.message ||
                "Unable to submit join request."
            );
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-page">
            <div className="auth-card">
                <div className="auth-brand">
                    <span className="logo-icon">C</span>
                    <span>CivicFix</span>
                </div>

                <h1>Set up your organization</h1>

                <p className="auth-subtitle">
                    Create a new organization or request to join an existing one.
                </p>

                {!mode && (
                    <>
                        <button
                            className="auth-button"
                            onClick={() => setMode("create")}
                        >
                            Create New Organization
                        </button>

                        <button
                            className="auth-button"
                            style={{ marginTop: "12px" }}
                            onClick={() => setMode("join")}
                        >
                            Join Existing Organization
                        </button>
                    </>
                )}

                {mode === "create" && (
                    <form onSubmit={handleCreateOrganization}>
                        <label>Organization Name</label>
                        <input
                            type="text"
                            placeholder="Enter organization name"
                            value={organizationName}
                            onChange={(e) => setOrganizationName(e.target.value)}
                            required
                        />

                        <label>Organization Type</label>
                        <select
                            value={organizationType}
                            onChange={(e) => setOrganizationType(e.target.value)}
                            required
                        >
                            <option value="Housing Society">Housing Society</option>
                            <option value="Government Department">Government Department</option>
                            <option value="Community">Community</option>
                        </select>

                        <button
                            type="submit"
                            className="auth-button"
                            disabled={loading}
                        >
                            {loading ? "Creating..." : "Create Organization"}
                        </button>
                    </form>
                )}

                {mode === "join" && (
                    <form onSubmit={handleJoinOrganization}>
                        <label>Select Organization</label>
                        <select
                            value={selectedOrganization}
                            onChange={(e) => setSelectedOrganization(e.target.value)}
                            required
                        >
                            <option value="">Choose an organization</option>
                            {organizations.map((organization) => (
                                <option
                                    key={organization.id}
                                    value={organization.id}
                                >
                                    {organization.name} ({organization.organization_type})
                                </option>
                            ))}
                        </select>

                        <button
                            type="submit"
                            className="auth-button"
                            disabled={loading || !selectedOrganization}
                        >
                            {loading ? "Submitting..." : "Request to Join"}
                        </button>
                    </form>
                )}

                {message && (
                    <p className="auth-error">{message}</p>
                )}

                {mode && (
                    <button
                        type="button"
                        className="auth-switch"
                        onClick={() => {
                            setMode("");
                            setMessage("");
                        }}
                    >
                        ← Back
                    </button>
                )}

                <button
                    type="button"
                    className="auth-switch"
                    onClick={onLogout}
                >
                    Logout
                </button>
            </div>
        </div>
    );
}

export default OrganizationOnboarding;
