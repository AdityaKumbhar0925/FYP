import React, { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Lock, User, LogIn, UserPlus, Eye, EyeOff, ShieldOff, Loader2, ArrowLeft } from 'lucide-react';
import { useAuth } from '../context/useAuth';
import './Login.css';

const Login = () => {
  const { adminEnabled, isAuthenticated, canAccessStudio, authLoading, login, registerStudent } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const requestedFrom = location.state?.from;

  const [mode, setMode] = useState('login'); // 'login' | 'register'
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  if (!authLoading && isAuthenticated) {
    const dest = canAccessStudio ? (requestedFrom || '/admin') : '/visualizer';
    return <Navigate to={dest} replace />;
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
      const loggedInUser =
        mode === 'register'
          ? await registerStudent(username.trim(), password)
          : await login(username.trim(), password);

      if (loggedInUser.role === 'admin' || loggedInUser.role === 'instructor') {
        navigate(requestedFrom || '/admin', { replace: true });
      } else {
        navigate('/visualizer', { replace: true });
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-shell">
      <div className="login-card glass-panel">
        <span className="eyebrow-badge">
          <Lock size={13} /> Role-Based Access
        </span>
        <h2 className="login-title">
          {mode === 'login' ? (
            <>Sign in to <span className="text-gradient">CommLearn</span></>
          ) : (
            <>Create <span className="text-gradient">Student Account</span></>
          )}
        </h2>
        <p className="login-subtitle">
          {mode === 'login'
            ? 'Sign in with your Student, Instructor, or Admin account.'
            : 'Register a new Student account to explore published communication labs.'}
        </p>

        {!authLoading && !adminEnabled && (
          <div className="login-prod-banner">
            <ShieldOff size={16} />
            <span>
              <strong>Public Production Mode:</strong> Admin &amp; Instructor studio access is disabled. Student sign-in remains active.
            </span>
          </div>
        )}

        <div className="login-mode-tabs" role="tablist">
          <button
            type="button"
            className={`login-mode-btn ${mode === 'login' ? 'active' : ''}`}
            onClick={() => {
              setMode('login');
              setError(null);
            }}
          >
            <LogIn size={14} /> Sign In
          </button>
          <button
            type="button"
            className={`login-mode-btn ${mode === 'register' ? 'active' : ''}`}
            onClick={() => {
              setMode('register');
              setError(null);
            }}
          >
            <UserPlus size={14} /> Student Sign Up
          </button>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="login-field">
            <label htmlFor="auth-username">Username</label>
            <div className="login-input-wrap">
              <User size={16} className="login-input-icon" />
              <input
                id="auth-username"
                type="text"
                autoComplete="username"
                placeholder={mode === 'register' ? 'Choose a username (3-32 chars)' : 'admin / instructor / student'}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={submitting || authLoading}
              />
            </div>
          </div>

          <div className="login-field">
            <label htmlFor="auth-password">Password</label>
            <div className="login-input-wrap">
              <Lock size={16} className="login-input-icon" />
              <input
                id="auth-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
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
            {submitting ? (
              <Loader2 size={17} className="spinner" />
            ) : mode === 'register' ? (
              <UserPlus size={17} />
            ) : (
              <LogIn size={17} />
            )}
            {submitting
              ? 'Please wait...'
              : mode === 'register'
              ? 'Create Student Account'
              : 'Sign In'}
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
