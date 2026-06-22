import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, Radio, Zap } from 'lucide-react';
import './Home.css';

const Home = () => {
  return (
    <div className="home-container">
      <div className="hero-section text-center">
        <div className="badge glass-panel">
          <Zap size={14} className="badge-icon" /> Next-Gen Learning
        </div>
        <h1 className="hero-title">
          Master Digital Communication <br /> <span className="text-gradient">Interactively</span>
        </h1>
        <p className="hero-subtitle">
          Visualize AM, FM, and PM signals in real-time. Explore frequency, modulation index, and carrier dynamics with a stunning interface.
        </p>
        <div className="hero-actions">
          <Link to="/visualizer" className="btn btn-primary btn-lg">
            Start Visualizer
          </Link>
          <a href="#features" className="btn btn-outline btn-lg">
            Learn More
          </a>
        </div>
      </div>

      <div id="features" className="features-grid">
        <div className="feature-card glass-panel">
          <div className="feature-icon-wrapper">
            <Activity className="text-gradient" size={32} />
          </div>
          <h3>Amplitude Modulation</h3>
          <p>Understand how carrier wave amplitude varies in proportion to the message signal.</p>
        </div>
        <div className="feature-card glass-panel">
          <div className="feature-icon-wrapper">
            <Radio className="text-gradient" size={32} />
          </div>
          <h3>Frequency Modulation</h3>
          <p>Visualize the shift in the carrier frequency based on the instantaneous amplitude of the message.</p>
        </div>
        <div className="feature-card glass-panel">
          <div className="feature-icon-wrapper" style={{color: "var(--success)"}}>
            <Zap size={32} />
          </div>
          <h3>Phase Modulation</h3>
          <p>Watch how the phase of the carrier wave is modulated, forming the basis of digital communications.</p>
        </div>
      </div>
    </div>
  );
};

export default Home;
