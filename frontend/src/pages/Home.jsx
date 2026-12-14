
import "../App.css";

function Home({ onLogin, onRegister }) {
    return (
        <div className="home-page">

            <nav className="home-navbar">
                <div className="home-logo">
                    <span className="logo-icon">C</span>
                    CivicFix
                </div>

                <div className="home-nav-links">
                    <a href="#features">Features</a>
                    <a href="#about">About</a>

                    <button
                        className="home-login-btn"
                        onClick={onLogin}
                    >
                        Login
                    </button>

                    <button
                        className="home-register-btn"
                        onClick={onRegister}
                    >
                        Get Started
                    </button>
                </div>
            </nav>

            <section className="home-hero">
                <div className="hero-content">
                    <span className="hero-tag">
                        BUILDING BETTER COMMUNITIES
                    </span>

                    <h1>
                        Your Voice.
                        <br />
                        Your Community.
                        <br />
                        <span>Our Responsibility.</span>
                    </h1>

                    <p>
                        Report issues, track complaints, and stay
                        connected with your community. CivicFix makes
                        problem-solving simpler and more transparent.
                    </p>

                    <div className="hero-buttons">
                        <button
                            className="hero-primary-btn"
                            onClick={onRegister}
                        >
                            Get Started →
                        </button>

                        <button
                            className="hero-secondary-btn"
                            onClick={onLogin}
                        >
                            Sign In
                        </button>
                    </div>

                    <div className="hero-trust">
                        <span>✓ Easy complaint reporting</span>
                        <span>✓ Transparent tracking</span>
                        <span>✓ Better communication</span>
                    </div>
                </div>

                <div className="hero-visual">
                    <div className="hero-illustration">
                        <div className="illustration-icon">🏙️</div>
                        <h2>Better communities start here.</h2>
                        <p>
                            Every concern matters. Every solution counts.
                        </p>

                        <div className="illustration-stats">
                            <div>
                                <strong>01</strong>
                                <span>Report</span>
                            </div>

                            <div>
                                <strong>02</strong>
                                <span>Track</span>
                            </div>

                            <div>
                                <strong>03</strong>
                                <span>Resolve</span>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <section className="home-features" id="features">
                <div className="section-heading">
                    <span>WHAT YOU CAN DO</span>
                    <h2>Making community management easier</h2>
                    <p>
                        One platform to report, manage, and resolve
                        everyday community issues.
                    </p>
                </div>

                <div className="feature-grid">
                    <div className="feature-card">
                        <div className="feature-icon">📝</div>
                        <h3>Report Issues</h3>
                        <p>
                            Submit complaints about maintenance,
                            facilities, and other community concerns.
                        </p>
                    </div>

                    <div className="feature-card">
                        <div className="feature-icon">🔍</div>
                        <h3>Track Progress</h3>
                        <p>
                            Follow complaint updates and know the
                            current status of your requests.
                        </p>
                    </div>

                    <div className="feature-card">
                        <div className="feature-icon">🤝</div>
                        <h3>Stay Connected</h3>
                        <p>
                            Improve communication between residents,
                            officers, and administrators.
                        </p>
                    </div>
                </div>
            </section>

            <section className="home-about" id="about">
                <h2>A better way to solve everyday problems.</h2>
                <p>
                    CivicFix brings residents and responsible
                    departments together through a simple,
                    organized complaint management platform.
                </p>

                <button
                    className="hero-primary-btn"
                    onClick={onRegister}
                >
                    Join CivicFix →
                </button>
            </section>

            <footer className="home-footer">
                <strong>CivicFix</strong>
                <span>Making communities better, one solution at a time.</span>
                <span>© 2026 CivicFix</span>
            </footer>

        </div>
    );
}

export default Home;
