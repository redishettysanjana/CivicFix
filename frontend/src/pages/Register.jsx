
import { useState } from "react";
import api from "../services/api";
import "../App.css";

function Register({ onLogin }) {
    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [message, setMessage] = useState("");
    const [success, setSuccess] = useState(false);
    const [loading, setLoading] = useState(false);

    const handleRegister = async (e) => {
        e.preventDefault();

        setMessage("");
        setSuccess(false);
        setLoading(true);

        try {
            await api.post("/auth/register", {
                full_name: fullName,
                email,
                password
            });

            setSuccess(true);
            setMessage("Account created successfully! You can now log in.");
            setFullName("");
            setEmail("");
            setPassword("");
        } catch (error) {
            setMessage(
                error.response?.data?.message || "Registration failed"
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

                <h1>Create your account</h1>

                <p className="auth-subtitle">
                    Join CivicFix and help build a better community.
                </p>

                <form onSubmit={handleRegister}>

                    <label>Full Name</label>
                    <input
                        type="text"
                        placeholder="Enter your full name"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        required
                    />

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
                        placeholder="Create a password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        minLength={6}
                        required
                    />

                    {message && (
                        <p className={success ? "auth-success" : "auth-error"}>
                            {message}
                        </p>
                    )}

                    {success ? (
                        <button
                            type="button"
                            className="auth-button"
                            onClick={onLogin}
                        >
                            Go to Login →
                        </button>
                    ) : (
                        <button
                            type="submit"
                            className="auth-button"
                            disabled={loading}
                        >
                            {loading ? "Creating Account..." : "Create Account"}
                        </button>
                    )}

                </form>

                <p className="auth-switch">
                    Already have an account?{" "}
                    <button type="button" onClick={onLogin}>
                        Login
                    </button>
                </p>

            </div>
        </div>
    );
}

export default Register;
