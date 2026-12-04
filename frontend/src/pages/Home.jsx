import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, GitBranch, BarChart3, Code2, ArrowRight, Zap } from 'lucide-react';
import { useAuth } from '../context/useAuth';
import './Home.css';

const MODULES = [
  {
    to: '/visualizer',
    icon: Activity,
    tag: 'Modulation',
    title: 'Signal Visualizer',
    description:
      'Explore AM, FM, PM, ASK, 16-QAM, and OFDM waveforms with real-time carrier, message, and I/Q constellation plots.',
    cta: 'Open Visualizer',
  },
  {
    to: '/demodulator',
    icon: GitBranch,
    tag: 'Receiver Pipeline',
    title: 'Step-by-Step Demodulator',
    description:
      'Watch any signal transform stage by stage—from AWGN channel and mixing/rectification to LPF, constellation, and bit recovery.',
    cta: 'Open Demodulator',
  },
  {
    to: '/visualizer?tab=custom_ber_comparison',
    icon: BarChart3,
    tag: 'Channel Analysis',
    title: 'Eye Diagrams & BER Labs',
    description:
      'Inspect Nyquist raised-cosine pulse shaping, eye opening under noise, and Monte Carlo vs. theoretical BER curves.',
    cta: 'Explore Channel Labs',
  },
  {
    to: '/admin',
    icon: Code2,
    tag: 'Extensibility',
    title: 'Custom Simulation Studio',
    description:
      'Upload or write custom NumPy simulation scripts, test them in an isolated sandbox, and publish tabs to students.',
    cta: 'Open Admin Studio',
  },
];

const Home = () => {
  const { adminEnabled, isAuthenticated, canAccessStudio } = useAuth();
  const showStudioCard = adminEnabled && (!isAuthenticated || canAccessStudio);
  const visibleModules = showStudioCard
    ? MODULES
    : MODULES.filter((mod) => mod.to !== '/admin');

  return (
    <div className="home-container">
      <section className="hero-section text-center">
        <div className="eyebrow-badge">
          <Zap size={13} /> Interactive Communications Workbench
        </div>
        <h1 className="hero-title">
          Master Digital Communication <br />
          <span className="text-gradient">Stage by Stage</span>
        </h1>
        <p className="hero-subtitle">
          Simulate modulation, channel noise, pulse shaping, BER performance, and step-by-step demodulation in one unified workspace.
        </p>
        <div className="hero-actions">
          <Link to="/visualizer" className="btn btn-primary btn-lg">
            Start Visualizer
          </Link>
          <Link to="/demodulator" className="btn btn-outline btn-lg">
            Demodulation Lab
          </Link>
        </div>
      </section>

      <section id="modules" className="modules-grid">
        {visibleModules.map((mod) => {
          const Icon = mod.icon;
          return (
            <Link key={mod.title} to={mod.to} className="module-card glass-panel">
              <div className="module-card-top">
                <div className="feature-icon-wrapper">
                  <Icon size={24} />
                </div>
                <span className="module-tag">{mod.tag}</span>
              </div>
              <h3>{mod.title}</h3>
              <p>{mod.description}</p>
              <span className="module-cta">
                {mod.cta} <ArrowRight size={15} />
              </span>
            </Link>
          );
        })}
      </section>
    </div>
  );
};

export default Home;
