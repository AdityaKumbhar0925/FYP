import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../App';
import { Activity, Radio, Shield, LayoutDashboard, Moon, Sun } from 'lucide-react';
import './Navbar.css';

const Navbar = () => {
  const { isAdmin, setIsAdmin } = useAuth();
  const location = useLocation();
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    // Setup initial sleek dark mode
    document.documentElement.setAttribute('data-theme', 'dark');
  }, []);

  const toggleAdmin = () => setIsAdmin(!isAdmin);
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
          {isAdmin && (
            <Link to="/admin" className={`nav-link ${isActive('/admin')}`}>
              <LayoutDashboard size={18} /> Admin Panel
            </Link>
          )}
        </div>

        <div className="navbar-actions">
          <button className="btn btn-outline theme-toggle" onClick={toggleTheme} style={{marginRight: '12px', padding: '8px'}}>
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button 
            className={`btn ${isAdmin ? 'btn-primary' : 'btn-outline'}`}
            onClick={toggleAdmin}
          >
            <Shield size={18} />
            {isAdmin ? 'Admin Mode (ON)' : 'Student Mode'}
          </button>
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
