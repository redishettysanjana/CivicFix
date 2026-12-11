import { useEffect, useState } from "react";
import api from "./services/api";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Complaints from "./pages/Complaints";
import OfficerDashboard from "./pages/OfficerDashboard";
import ResidentDashboard from "./pages/ResidentDashboard";

const organizationId = "eb5c2276-1ba4-4c95-ae3e-70f2db0523f1";

function App() {
    const [isLoggedIn, setIsLoggedIn] = useState(
        Boolean(localStorage.getItem("access_token"))
    );

    const [role, setRole] = useState("");
    const [activePage, setActivePage] = useState("dashboard");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        if (!isLoggedIn) {
            setLoading(false);
            return;
        }

        const fetchRole = async () => {
            try {
                const token = localStorage.getItem("access_token");

                const response = await api.get(
                    `/organizations/${organizationId}/my-role`,
                    {
                        headers: {
                            Authorization: `Bearer ${token}`
                        }
                    }
                );

                setRole(response.data.role);
            } catch (err) {
                setError(
                    err.response?.data?.message ||
                    "Unable to identify your organization role"
                );
            } finally {
                setLoading(false);
            }
        };

        fetchRole();
    }, [isLoggedIn]);

    const handleLogout = () => {
        localStorage.removeItem("access_token");
        setIsLoggedIn(false);
        setRole("");
        setActivePage("dashboard");
        setError("");
        setLoading(false);
    };

    if (!isLoggedIn) {
        return <Login onLogin={() => {
            setLoading(true);
            setError("");
            setIsLoggedIn(true);
        }} />;
    }

    if (loading) {
        return <p className="dashboard-message">Loading your dashboard...</p>;
    }

    if (error) {
        return (
            <div className="dashboard-message">
                <p className="dashboard-error">{error}</p>
                <button onClick={handleLogout}>Logout</button>
            </div>
        );
    }

    if (role === "officer") {
        return <OfficerDashboard onLogout={handleLogout} />;
    }

    if (role === "admin") {
        return (
            <div>
                <nav className="main-navigation">
                    <button
                        className={activePage === "dashboard" ? "active" : ""}
                        onClick={() => setActivePage("dashboard")}
                    >
                        Dashboard
                    </button>

                    <button
                        className={activePage === "complaints" ? "active" : ""}
                        onClick={() => setActivePage("complaints")}
                    >
                        Manage Complaints
                    </button>

                    <button
                        className="nav-logout"
                        onClick={handleLogout}
                    >
                        Logout
                    </button>
                </nav>

                {activePage === "dashboard" ? (
                    <Dashboard />
                ) : (
                    <Complaints />
                )}
            </div>
        );
    }

    if (role === "resident") {
      return <ResidentDashboard onLogout={handleLogout} />;
    }

    return (
        <div className="dashboard-message">
            <h2>Welcome to CivicFix</h2>
            <p>Your role is: {role || "Unknown"}</p>
            <p>This dashboard is not available yet.</p>
            <button onClick={handleLogout}>Logout</button>
        </div>
    );
}

export default App;
