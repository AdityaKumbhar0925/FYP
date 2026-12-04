import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import SignalVisualizer from './pages/SignalVisualizer';
import Demodulator from './pages/Demodulator';
import AdminPanel from './pages/AdminPanel';
import Login from './pages/Login';
import './index.css';

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="app-container">
          <Navbar />
          <main className="main-content">
            <div className="container">
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/visualizer" element={<SignalVisualizer />} />
                <Route path="/demodulator" element={<Demodulator />} />
                <Route path="/login" element={<Login />} />
                <Route path="/admin" element={<AdminPanel />} />
              </Routes>
            </div>
          </main>
          <footer className="app-footer">
            SVNIT Surat
          </footer>
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
