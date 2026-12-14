
import { useState } from "react";
import api from "../services/api";
import "../App.css";

function Login({ onLogin, onRegister }) {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleLogin = async (e) => {
        e.preventDefault();

        setMessage("");
        setLoading(true);

        try {
            const response = await api.post("/auth/login", {
                email,
                password
            });

            localStorage.setItem(
                "access_token",
                response.data.access_token
            );

            onLogin();
        } catch (error) {
            setMessage(
                error.response?.data?.message || "Login failed"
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

                <h1>Welcome back!</h1>

                <p className="auth-subtitle">
                    Sign in to manage and track your community complaints.
                </p>

                <form onSubmit={handleLogin}>

                    <label>Email Address</label>
                    <input
                        type="email"
                        placeholder="Enter your email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                    />

                    <label>Password</label>
                    <input
                        type="password"
                        placeholder="Enter your password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />

                    {message && (
                        <p className="auth-error">{message}</p>
                    )}

                    <button
                        type="submit"
                        className="auth-button"
                        disabled={loading}
                    >
                        {loading ? "Signing in..." : "Sign In →"}
                    </button>

                </form>

                <p className="auth-switch">
                    Don't have an account?{" "}
                    <button type="button" onClick={onRegister}>
                        Create Account
                    </button>
                </p>

            </div>
        </div>
    );
}

export default Login;
