import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/useAuth';
import { Activity, Radio, Shield, LayoutDashboard, Moon, Sun, GitBranch, LogIn, LogOut } from 'lucide-react';
import './Navbar.css';

const Navbar = () => {
  const { adminEnabled, user, role, isAuthenticated, canAccessStudio, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    // Setup initial sleek dark mode
    document.documentElement.setAttribute('data-theme', 'dark');
  }, []);

  const handleLogout = () => {
    logout();
    if (location.pathname === '/admin') {
      navigate('/');
    }
  };
  const toggleTheme = () => {
    const nextTheme = !isDark;
    setIsDark(nextTheme);
    document.documentElement.setAttribute('data-theme', nextTheme ? 'dark' : 'light');
  };

  const isActive = (path) => location.pathname === path ? 'active' : '';

  return (
    <nav className="navbar glass-panel">
      <div className="navbar-container">
        <Link to="/" className="navbar-logo">
          <Radio className="logo-icon" size={28} />
          <span className="logo-text text-gradient">CommLearn</span>
        </Link>
        
        <div className="navbar-links">
          <Link to="/" className={`nav-link ${isActive('/')}`}>
            Home
          </Link>
          <Link to="/visualizer" className={`nav-link ${isActive('/visualizer')}`}>
            <Activity size={18} /> Visualizer
          </Link>
          <Link to="/demodulator" className={`nav-link ${isActive('/demodulator')}`}>
            <GitBranch size={18} /> Demodulator
          </Link>
          {canAccessStudio && (
            <Link to="/admin" className={`nav-link ${isActive('/admin')}`}>
              <LayoutDashboard size={18} /> {role === 'admin' ? 'Admin Panel' : 'Studio'}
            </Link>
          )}
        </div>

        <div className="navbar-actions">
          <button
            className="btn btn-outline theme-toggle"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {isDark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
          {isAuthenticated ? (
            <>
              <span className={`role-pill role-${role}`} title={`Signed in as ${user?.username} (${role})`}>
                <Shield size={13} />
                {user?.username} · {role}
              </span>
              <button
                className="btn btn-sm btn-outline"
                onClick={handleLogout}
                title="Sign out"
              >
                <LogOut size={15} />
                Logout
              </button>
            </>
          ) : (
            <Link to="/login" className="btn btn-sm btn-outline">
              <LogIn size={15} />
              {adminEnabled ? 'Login' : 'Student Login'}
            </Link>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
