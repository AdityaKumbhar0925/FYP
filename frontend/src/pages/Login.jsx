import React, { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Lock, User, LogIn, Eye, EyeOff, ShieldOff, Loader2, ArrowLeft } from 'lucide-react';
import { useAuth } from '../context/useAuth';
import './Login.css';

const Login = () => {
  const { adminEnabled, isAdmin, authLoading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || '/admin';

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  if (!authLoading && isAdmin && adminEnabled) {
    return <Navigate to={redirectTo} replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      setError('Please enter both username and password.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await login(username.trim(), password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message || 'Login failed.');
    } finally {
      setSubmitting(false);
    }
  };

  if (!authLoading && !adminEnabled) {
    return (
      <div className="login-shell">
        <div className="login-card glass-panel login-disabled-card">
          <div className="login-icon-badge disabled">
            <ShieldOff size={28} />
          </div>
          <h2>Admin Disabled in Production</h2>
          <p className="login-subtitle">
            Admin login and script uploads are disabled on this public deployment. All published modulation and demodulation labs remain available to students.
          </p>
          <div className="login-actions-row">
            <Link to="/visualizer" className="btn btn-primary">
              Open Visualizer
            </Link>
            <Link to="/demodulator" className="btn btn-outline">
              Open Demodulator
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="login-shell">
      <div className="login-card glass-panel">
        <span className="eyebrow-badge">
          <Lock size={13} /> Admin Authentication
        </span>
        <h2 className="login-title">
          Sign in to <span className="text-gradient">Script Studio</span>
        </h2>
        <p className="login-subtitle">
          Enter your administrator credentials to upload, test, and publish modulation or demodulation scripts.
        </p>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="login-field">
            <label htmlFor="admin-username">Username</label>
            <div className="login-input-wrap">
              <User size={16} className="login-input-icon" />
              <input
                id="admin-username"
                type="text"
                autoComplete="username"
                placeholder="admin"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={submitting || authLoading}
              />
            </div>
          </div>

          <div className="login-field">
            <label htmlFor="admin-password">Password</label>
            <div className="login-input-wrap">
              <Lock size={16} className="login-input-icon" />
              <input
                id="admin-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={submitting || authLoading}
              />
              <button
                type="button"
                className="password-toggle-btn"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          {error && <div className="login-error">{error}</div>}

          <button
            type="submit"
            className="btn btn-primary login-submit-btn"
            disabled={submitting || authLoading}
          >
            {submitting ? <Loader2 size={17} className="spinner" /> : <LogIn size={17} />}
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <Link to="/" className="login-back-link">
          <ArrowLeft size={14} /> Back to Home
        </Link>
      </div>
    </div>
  );
};

export default Login;
