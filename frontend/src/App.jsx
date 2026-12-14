
import { useEffect, useState } from "react";
import api from "./services/api";

import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";

import Dashboard from "./pages/Dashboard";
import Complaints from "./pages/Complaints";
import OfficerDashboard from "./pages/OfficerDashboard";
import ResidentDashboard from "./pages/ResidentDashboard";

const organizationId = "e21da867-6645-4bef-88c8-0d0d4a7f3ad4";

function App() {
    const [isLoggedIn, setIsLoggedIn] = useState(
        Boolean(localStorage.getItem("access_token"))
    );

    const [role, setRole] = useState("");
    const [activePage, setActivePage] = useState("dashboard");
    const [publicPage, setPublicPage] = useState("home");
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

    const handleLogin = () => {
        setLoading(true);
        setError("");
        setIsLoggedIn(true);
    };

    const handleLogout = () => {
        localStorage.removeItem("access_token");
        setIsLoggedIn(false);
        setRole("");
        setActivePage("dashboard");
        setPublicPage("home");
        setError("");
        setLoading(false);
    };

    // PUBLIC PAGES

    if (!isLoggedIn) {
        if (publicPage === "login") {
            return (
                <Login
                    onLogin={handleLogin}
                    onRegister={() => setPublicPage("register")}
                />
            );
        }

        if (publicPage === "register") {
            return (
                <Register
                    onLogin={() => setPublicPage("login")}
                />
            );
        }

        return (
            <Home
                onLogin={() => setPublicPage("login")}
                onRegister={() => setPublicPage("register")}
            />
        );
    }

    // LOADING

    if (loading) {
        return (
            <p className="dashboard-message">
                Loading your dashboard...
            </p>
        );
    }

    // ERROR

    if (error) {
        return (
            <div className="dashboard-message">
                <p className="dashboard-error">{error}</p>
                <button onClick={handleLogout}>Logout</button>
            </div>
        );
    }

    // OFFICER DASHBOARD

    if (role === "officer") {
        return <OfficerDashboard onLogout={handleLogout} />;
    }

    // ADMIN DASHBOARD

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

    // RESIDENT DASHBOARD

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
