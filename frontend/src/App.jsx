
import { useEffect, useState } from "react";
import api from "./services/api";

import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import OrganizationOnboarding from "./pages/OrganizationOnboarding";

import Dashboard from "./pages/Dashboard";
import Complaints from "./pages/Complaints";
import OfficerDashboard from "./pages/OfficerDashboard";
import ResidentDashboard from "./pages/ResidentDashboard";

function App() {
    const [isLoggedIn, setIsLoggedIn] = useState(
        Boolean(localStorage.getItem("access_token"))
    );

    const [organizationId, setOrganizationId] = useState(
        localStorage.getItem("civicfix_org_id") || ""
    );

    const [role, setRole] = useState("");
    const [activePage, setActivePage] = useState("dashboard");
    const [publicPage, setPublicPage] = useState("home");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [needsOnboarding, setNeedsOnboarding] = useState(false);

    useEffect(() => {
        if (!isLoggedIn) {
            setLoading(false);
            return;
        }

        const fetchOrganizationAndRole = async () => {
            setLoading(true);
            setError("");

            try {
                // Fetch the logged-in user's organization
                const organizationResponse = await api.get(
                    "/organizations/my-organizations"
                );

                const organizations =
                    organizationResponse.data.organizations || [];

                // User has not joined or created an organization
                if (organizations.length === 0) {
                    localStorage.removeItem("civicfix_org_id");
                    setOrganizationId("");
                    setRole("");
                    setNeedsOnboarding(true);
                    return;
                }

                // Each user belongs to one organization
                const organization = organizations[0];

                localStorage.setItem(
                    "civicfix_org_id",
                    organization.id
                );

                setOrganizationId(organization.id);
                setRole(organization.role);
                setNeedsOnboarding(false);

            } catch (err) {
                setError(
                    err.response?.data?.message ||
                    "Unable to load your organization."
                );
            } finally {
                setLoading(false);
            }
        };

        fetchOrganizationAndRole();
    }, [isLoggedIn]);

    const handleLogin = () => {
        setLoading(true);
        setError("");
        setNeedsOnboarding(false);
        setIsLoggedIn(true);
    };

    const handleOrganizationComplete = (newOrganizationId) => {
        localStorage.setItem(
            "civicfix_org_id",
            newOrganizationId
        );

        setOrganizationId(newOrganizationId);
        setNeedsOnboarding(false);
        setLoading(true);
    };

    const handleLogout = () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("civicfix_org_id");

        setIsLoggedIn(false);
        setOrganizationId("");
        setRole("");
        setActivePage("dashboard");
        setPublicPage("home");
        setNeedsOnboarding(false);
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

    // ORGANIZATION ONBOARDING

    if (needsOnboarding) {
        return (
            <OrganizationOnboarding
                onComplete={handleOrganizationComplete}
                onLogout={handleLogout}
            />
        );
    }

    // OFFICER DASHBOARD

    if (role === "officer") {
        return (
            <OfficerDashboard
                onLogout={handleLogout}
                organizationId={organizationId}
            />
        );
    }

    // ADMIN DASHBOARD

    if (role === "admin") {
        return (
            <div>
                <nav className="main-navigation">
                    <button
                        className={
                            activePage === "dashboard" ? "active" : ""
                        }
                        onClick={() => setActivePage("dashboard")}
                    >
                        Dashboard
                    </button>

                    <button
                        className={
                            activePage === "complaints" ? "active" : ""
                        }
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
                    <Dashboard organizationId={organizationId} />
                ) : (
                    <Complaints organizationId={organizationId} />
                )}
            </div>
        );
    }

    // RESIDENT DASHBOARD

    if (role === "resident") {
        return (
            <ResidentDashboard
                onLogout={handleLogout}
                organizationId={organizationId}
            />
        );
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