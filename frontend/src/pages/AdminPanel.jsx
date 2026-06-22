import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useAuth } from '../App';
import { ShieldAlert, UploadCloud, Terminal, Play, Loader2, BarChart2, Globe, Edit, Trash2, Code, Zap, FileCode } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import './AdminPanel.css';

const AdminPanel = () => {
  const { isAdmin } = useAuth();
  const fileInputRef = useRef(null);
  
  const [file, setFile] = useState(null);
  const [editorMode, setEditorMode] = useState(false);
  const [editorCode, setEditorCode] = useState('');
  const [editorFilename, setEditorFilename] = useState('');
  const [loading, setLoading] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [output, setOutput] = useState(null);
  const [chartData, setChartData] = useState(null);
  const [activeScripts, setActiveScripts] = useState([]);

  const fetchActiveScripts = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/signals/list');
      const data = await res.json();
      if (data.custom) {
        setActiveScripts(data.custom);
      }
    } catch(err) {
      console.error(err);
    }
  };

  useEffect(() => {
    if (isAdmin) {
      fetchActiveScripts();
    }
  }, [isAdmin]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (selectedFile.name.endsWith('.py')) {
        setFile(selectedFile);
        setOutput(null);
        setChartData(null);
      } else {
        alert('Please upload a Python (.py) file only.');
      }
    }
  };

  const getActiveFile = useCallback(() => {
    if (editorMode) {
      if (!editorCode || !editorFilename) return null;
      const filename = editorFilename.endsWith('.py') ? editorFilename : `${editorFilename}.py`;
      return new File([editorCode], filename, { type: 'text/plain' });
    }
    return file;
  }, [file, editorMode, editorCode, editorFilename]);

  const canExecute = editorMode 
    ? (editorCode.trim().length > 0 && editorFilename.trim().length > 0) 
    : !!file;

  const executeCustomScript = useCallback(async () => {
    const scriptFile = getActiveFile();
    if (!scriptFile) {
      setOutput({ type: 'error', text: 'Please provide both a filename and code.' });
      return;
    }
    
    setLoading(true);
    
    const formData = new FormData();
    formData.append('file', scriptFile);
    formData.append('params', JSON.stringify({}));

    try {
      const response = await fetch('http://localhost:8000/api/admin/execute', {
        method: 'POST',
        body: formData,
      });
      
      const result = await response.json();
      
      if (result.error) {
        setOutput({ type: 'error', text: result.error });
        setChartData(null);
      } else {
        setOutput({ 
          type: 'success', 
          stdout: result.stdout, 
          stderr: result.stderr,
          code: result.return_code
        });

        try {
          if (result.stdout) {
            const parsed = JSON.parse(result.stdout.trim());
            if (parsed.time && parsed.signal) {
              const formattedData = parsed.time.map((t, i) => ({
                time: t.toFixed(3),
                Signal: parsed.signal[i],
              }));
              setChartData(formattedData);
            } else {
              setChartData(null);
            }
          }
        } catch (e) {
          setChartData(null);
        }
      }
    } catch (err) {
      setOutput({ type: 'error', text: 'Network Error: Failed to connect to execution server.' });
      setChartData(null);
    } finally {
      setLoading(false);
    }
  }, [getActiveFile]);

  // Debounced auto-execution when file is uploaded
  useEffect(() => {
    if (file && !editorMode) {
      const timeoutId = setTimeout(() => {
        executeCustomScript();
      }, 400);
      return () => clearTimeout(timeoutId);
    }
  }, [file, editorMode]);

  const handlePublish = async () => {
    const scriptFile = getActiveFile();
    if (!scriptFile) {
      alert('Please provide both a filename and code.');
      return;
    }
    setPublishing(true);
    
    const formData = new FormData();
    formData.append('file', scriptFile);
    
    try {
      const response = await fetch('http://localhost:8000/api/admin/publish', {
        method: 'POST',
        body: formData,
      });
      const result = await response.json();
      if (result.error) {
        alert(result.error);
      } else {
        alert(result.message);
        fetchActiveScripts();
      }
    } catch(err) {
      alert("Failed to publish to server.");
    } finally {
      setPublishing(false);
    }
  };

  const handleEditScript = async (scriptName) => {
    try {
      const res = await fetch(`http://localhost:8000/api/admin/script/${scriptName}`);
      const data = await res.json();
      if (data.success) {
        setEditorMode(true);
        setEditorFilename(`${scriptName}.py`);
        setEditorCode(data.code);
        setFile(null);
        setOutput(null);
        setChartData(null);
      } else {
        alert(data.error || "Failed to fetch script.");
      }
    } catch(err) {
      console.error(err);
      alert("Network Error: Failed to fetch script code.");
    }
  };

  const handleDeleteScript = async (scriptName) => {
    if (!window.confirm(`Are you sure you want to delete "${scriptName}"? This action cannot be undone.`)) return;
    try {
      const res = await fetch(`http://localhost:8000/api/admin/delete/${scriptName}`, {
        method: 'DELETE'
      });
      const data = await res.json();
      if (data.success) {
        fetchActiveScripts();
      } else {
        alert(data.error || "Failed to delete script.");
      }
    } catch(err) {
      console.error(err);
      alert("Network Error: Failed to delete script.");
    }
  };

  if (!isAdmin) {
    return (
      <div className="access-denied glass-panel">
        <ShieldAlert size={64} className="error-icon" />
        <h2>Access Denied</h2>
        <p>You must enable Admin Mode in the navigation bar to access this secure area.</p>
      </div>
    );
  }

  return (
    <div className="admin-container">
      <div className="admin-header glass-panel">
        <div className="badge glass-panel" style={{marginBottom: 0}}>
          <Zap size={14} className="badge-icon" /> Admin Console
        </div>
        <h2>Custom Simulation <span className="text-gradient">Manager</span></h2>
        <p>Upload or write custom Python scripts to test them live. When satisfied with the output, publish them so all students can access them in the Visualizer.</p>
      </div>

      <div className="admin-grid">
        <div className="sidebar-cluster">
          <div className="upload-panel glass-panel">
            
            {/* Mode Toggle */}
            <div className="editor-toggle">
              <button 
                className={`toggle-btn ${!editorMode ? 'active' : ''}`}
                onClick={() => setEditorMode(false)}
              >
                <UploadCloud size={15} />
                Upload File
              </button>
              <button 
                className={`toggle-btn ${editorMode ? 'active' : ''}`}
                onClick={() => setEditorMode(true)}
              >
                <Code size={15} />
                Code Editor
              </button>
            </div>

            {/* Upload / Editor Area */}
            {!editorMode ? (
              <div 
                className="drop-zone"
                onClick={() => fileInputRef.current?.click()}
              >
                <UploadCloud size={40} className="upload-icon" />
                <p className={`upload-text ${file ? 'has-file' : ''}`}>
                  {file ? file.name : 'Click to upload a .py script'}
                </p>
                {!file && <span style={{fontSize: '0.8rem', color: 'var(--text-secondary)', opacity: 0.6}}>Python files only</span>}
                <input type="file" accept=".py" ref={fileInputRef} style={{ display: 'none' }} onChange={handleFileChange} />
              </div>
            ) : (
              <div className="code-editor-container">
                <input 
                  type="text" 
                  className="filename-input" 
                  placeholder="Filename  (e.g. my_simulation.py)" 
                  value={editorFilename}
                  onChange={(e) => setEditorFilename(e.target.value)}
                />
                <textarea 
                  className="code-textarea"
                  placeholder={"# Write your Python simulation here...\nimport numpy as np\nimport json, sys\n\ndef get_schema():\n    return []\n\ndef execute(params):\n    t = np.linspace(0, 1, 1000).tolist()\n    signal = np.sin(2 * np.pi * 5 * np.array(t)).tolist()\n    return {'time': t, 'signal': signal}"}
                  value={editorCode}
                  onChange={(e) => setEditorCode(e.target.value)}
                  spellCheck="false"
                ></textarea>
              </div>
            )}

            {/* Action Buttons */}
            <div className="action-buttons">
              <button 
                className="btn btn-primary execute-btn" 
                onClick={executeCustomScript} 
                disabled={!canExecute || loading}
              >
                {loading ? <Loader2 size={18} className="spinner" /> : <Play size={18} />}
                Test Script
              </button>
              <button 
                className="btn btn-outline execute-btn" 
                onClick={handlePublish} 
                disabled={!canExecute || publishing}
                style={{borderColor: 'var(--success)', color: 'var(--success)'}}
              >
                {publishing ? <Loader2 size={18} className="spinner" /> : <Globe size={18} />}
                Publish to Students
              </button>
            </div>

          </div>

          {/* Active Scripts List */}
          <div className="upload-panel glass-panel">
            <div className="scripts-section-title">
              <FileCode size={16} /> Published Simulations
            </div>
            <div className="scripts-list">
              {activeScripts.length === 0 ? (
                <div className="no-scripts">No custom simulations published yet.</div>
              ) : (
                activeScripts.map(script => (
                  <div key={script} className="active-script-item">
                    <span className="script-name">{script}</span>
                    <div className="script-actions">
                      <button 
                        className="script-action-btn edit" 
                        onClick={() => handleEditScript(script)} 
                        title="Edit this script"
                      >
                        <Edit size={15} />
                      </button>
                      <button 
                        className="script-action-btn delete" 
                        onClick={() => handleDeleteScript(script)} 
                        title="Delete this script"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Results Cluster */}
        <div className="results-cluster">
          <div className="terminal-panel glass-panel">
            <div className="terminal-header">
              <Terminal size={14} /> stdout / stderr console
            </div>
            <div className="terminal-body">
              {!output && !loading && <span style={{color: '#475569'}}>Awaiting script execution...</span>}
              {loading && <span style={{color: '#6366F1'}} className="blink">⚡ Allocating execution environment...</span>}
              {output?.type === 'error' && <div className="term-error">EXCEPTION: {output.text}</div>}
              {output?.type === 'success' && (
                <>
                  <div className="term-info">✓ Process exited with code {output.code}</div>
                  {output.stdout && <div className="term-stdout">{output.stdout}</div>}
                  {output.stderr && <div className="term-stderr">{output.stderr}</div>}
                </>
              )}
            </div>
          </div>

          {chartData && (
            <div className="custom-chart glass-panel">
              <div className="terminal-header chart-header">
                <BarChart2 size={14} /> Signal Visualization
              </div>
              <div style={{padding: '20px'}}>
                <ResponsiveContainer width="100%" height={350}>
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                    <XAxis dataKey="time" stroke="var(--text-secondary)" tick={{fill: 'var(--text-secondary)', fontSize: 12}} />
                    <YAxis stroke="var(--text-secondary)" tick={{fill: 'var(--text-secondary)', fontSize: 12}} />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'var(--card-bg)', 
                        border: '1px solid var(--card-border)', 
                        borderRadius: '12px', 
                        color: 'white',
                        backdropFilter: 'blur(16px)'
                      }} 
                      itemStyle={{ color: '#fff' }} 
                    />
                    <Line type="monotone" dataKey="Signal" stroke="var(--accent-secondary)" dot={false} strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdminPanel;
