import React, { createContext, useState, useContext } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import SignalVisualizer from './pages/SignalVisualizer';
import AdminPanel from './pages/AdminPanel';
import './index.css';

// Create a context for the User Role
export const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

function App() {
  const [isAdmin, setIsAdmin] = useState(false);

  return (
    <AuthContext.Provider value={{ isAdmin, setIsAdmin }}>
      <Router>
        <div className="app-container">
          <Navbar />
          <main className="main-content">
            <div className="container">
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/visualizer" element={<SignalVisualizer />} />
                <Route path="/admin" element={<AdminPanel />} />
              </Routes>
            </div>
          </main>
          <footer className="app-footer">
            SVNIT Surat
          </footer>
        </div>
      </Router>
    </AuthContext.Provider>
  );
}

export default App;
