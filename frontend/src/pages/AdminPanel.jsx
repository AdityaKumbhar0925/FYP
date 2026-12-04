import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/useAuth';
import {
  ShieldAlert,
  UploadCloud,
  Terminal,
  Play,
  Loader2,
  BarChart2,
  Globe,
  EyeOff,
  Save,
  Edit,
  Trash2,
  Code,
  Zap,
  FileCode,
  Activity,
  GitBranch,
  FilePlus2,
  Users,
  UserPlus,
  Shield,
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { adminApi, authApi } from '../api/client';
import './AdminPanel.css';

const AdminPanel = () => {
  const { adminEnabled, isAuthenticated, canAccessStudio, canPublish, isAdmin, role, user, authLoading, logout } = useAuth();
  const fileInputRef = useRef(null);

  const [targetCategory, setTargetCategory] = useState('modulation'); // 'modulation' | 'demodulation'
  const [file, setFile] = useState(null);
  const [editorMode, setEditorMode] = useState(false);
  const [editorCode, setEditorCode] = useState('');
  const [editorFilename, setEditorFilename] = useState('');
  const [loading, setLoading] = useState(false);
  const [savingDraft, setSavingDraft] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [statusNotice, setStatusNotice] = useState(null);
  const [output, setOutput] = useState(null);
  const [chartData, setChartData] = useState(null);
  const [demodPreviewSteps, setDemodPreviewSteps] = useState(null);
  const [folderScripts, setFolderScripts] = useState([]);

  // Admin-only User & Role management state
  const [usersList, setUsersList] = useState([]);
  const [newUsername, setNewUsername] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [newRole, setNewRole] = useState('student');
  const [userNotice, setUserNotice] = useState(null);

  const fetchScripts = useCallback(async () => {
    try {
      const data = await adminApi.listScripts(targetCategory);
      if (data.scripts) {
        setFolderScripts(data.scripts);
      }
    } catch (err) {
      if (err?.status === 401) {
        logout();
        return;
      }
      console.error(err);
    }
  }, [targetCategory, logout]);

  const fetchUsers = useCallback(async () => {
    if (!isAdmin) return;
    try {
      const data = await authApi.listUsers();
      if (Array.isArray(data?.users)) {
        setUsersList(data.users);
      }
    } catch (err) {
      if (err?.status === 401) logout();
    }
  }, [isAdmin, logout]);

  useEffect(() => {
    if (canAccessStudio) {
      fetchScripts();
    }
  }, [canAccessStudio, fetchScripts]);

  useEffect(() => {
    if (isAdmin) {
      fetchUsers();
    }
  }, [isAdmin, fetchUsers]);

  const handleCategorySwitch = (nextCat) => {
    if (nextCat === targetCategory) return;
    setTargetCategory(nextCat);
    setFile(null);
    setStatusNotice(null);
    setOutput(null);
    setChartData(null);
    setDemodPreviewSteps(null);
    if (editorMode) {
      setEditorCode('');
      setEditorFilename('');
    }
  };

  const handleLoadTemplate = async () => {
    try {
      const data = await adminApi.getTemplate(targetCategory);
      if (data.success) {
        setEditorMode(true);
        setEditorFilename(data.filename);
        setEditorCode(data.code);
        setFile(null);
        setStatusNotice(null);
        setOutput(null);
        setChartData(null);
        setDemodPreviewSteps(null);
      } else {
        setStatusNotice({ type: 'error', text: data.error || 'Could not load template.' });
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Failed to fetch template from backend.' });
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (selectedFile.name.endsWith('.py')) {
        setFile(selectedFile);
        setStatusNotice(null);
        setOutput(null);
        setChartData(null);
        setDemodPreviewSteps(null);
      } else {
        setStatusNotice({ type: 'error', text: 'Please upload a Python (.py) file only.' });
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
    ? editorCode.trim().length > 0 && editorFilename.trim().length > 0
    : !!file;

  const executeCustomScript = useCallback(async () => {
    const scriptFile = getActiveFile();
    if (!scriptFile) {
      setOutput({ type: 'error', text: 'Please provide both a filename and code.' });
      return;
    }

    setLoading(true);
    try {
      const result = await adminApi.executeScript(scriptFile, targetCategory, {});
      if (result.error) {
        setOutput({ type: 'error', text: result.error });
        setChartData(null);
        setDemodPreviewSteps(null);
      } else {
        setOutput({
          type: 'success',
          stdout: result.stdout,
          stderr: result.stderr,
          code: result.return_code,
        });

        try {
          if (result.stdout) {
            const parsed = JSON.parse(result.stdout.trim());
            if (Array.isArray(parsed.steps) && parsed.steps.length > 0) {
              setDemodPreviewSteps(parsed.steps);
              setChartData(null);
            } else if (Array.isArray(parsed.time) && Array.isArray(parsed.signal)) {
              const formattedData = parsed.time.map((t, i) => ({
                time: typeof t === 'number' ? t.toFixed(3) : t,
                Signal: parsed.signal[i],
              }));
              setChartData(formattedData);
              setDemodPreviewSteps(null);
            } else {
              setChartData(null);
              setDemodPreviewSteps(null);
            }
          }
        } catch {
          setChartData(null);
          setDemodPreviewSteps(null);
        }
      }
    } catch (err) {
      if (err?.status === 401) {
        logout();
        return;
      }
      setOutput({ type: 'error', text: err?.message || 'Network Error: Failed to connect to execution server.' });
      setChartData(null);
      setDemodPreviewSteps(null);
    } finally {
      setLoading(false);
    }
  }, [getActiveFile, targetCategory, logout]);

  useEffect(() => {
    if (file && !editorMode) {
      const timeoutId = setTimeout(() => {
        executeCustomScript();
      }, 400);
      return () => clearTimeout(timeoutId);
    }
  }, [file, editorMode, executeCustomScript]);

  const handleSaveDraft = async () => {
    const scriptFile = getActiveFile();
    if (!scriptFile) {
      setStatusNotice({ type: 'error', text: 'Please provide both a filename and code.' });
      return;
    }
    setSavingDraft(true);
    try {
      const result = await adminApi.saveDraft(scriptFile, targetCategory);
      if (result.error) {
        setStatusNotice({ type: 'error', text: result.error });
      } else {
        setStatusNotice({ type: 'info', text: result.message });
        fetchScripts();
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Failed to save draft to server.' });
    } finally {
      setSavingDraft(false);
    }
  };

  const handlePublish = async () => {
    const scriptFile = getActiveFile();
    if (!scriptFile) {
      setStatusNotice({ type: 'error', text: 'Please provide both a filename and code.' });
      return;
    }
    setPublishing(true);
    try {
      const result = await adminApi.publishScript(scriptFile, targetCategory);
      if (result.error) {
        setStatusNotice({ type: 'error', text: result.error });
      } else {
        setStatusNotice({ type: 'success', text: result.message });
        fetchScripts();
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Failed to publish to server.' });
    } finally {
      setPublishing(false);
    }
  };

  const handleTogglePublish = async (script) => {
    try {
      const res = script.published
        ? await adminApi.unpublishScript(script.name, targetCategory)
        : await adminApi.publishExisting(script.name, targetCategory);
      if (res.error) {
        setStatusNotice({ type: 'error', text: res.error });
      } else {
        setStatusNotice({ type: script.published ? 'info' : 'success', text: res.message });
        fetchScripts();
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Failed to update publication status.' });
    }
  };

  const handleEditScript = async (scriptName) => {
    try {
      const data = await adminApi.getScriptCode(scriptName, targetCategory);
      if (data.success) {
        setEditorMode(true);
        setEditorFilename(`${scriptName}.py`);
        setEditorCode(data.code);
        setFile(null);
        setStatusNotice(null);
        setOutput(null);
        setChartData(null);
        setDemodPreviewSteps(null);
      } else {
        setStatusNotice({ type: 'error', text: data.error || 'Failed to fetch script.' });
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Network Error: Failed to fetch script code.' });
    }
  };

  const handleDeleteScript = async (scriptName) => {
    if (!window.confirm(`Delete "${scriptName}.py" from ${targetCategory}? This action cannot be undone.`)) {
      return;
    }
    try {
      const data = await adminApi.deleteScript(scriptName, targetCategory);
      if (data.success) {
        setStatusNotice({ type: 'info', text: data.message });
        fetchScripts();
      } else {
        setStatusNotice({ type: 'error', text: data.error || 'Failed to delete script.' });
      }
    } catch {
      setStatusNotice({ type: 'error', text: 'Network Error: Failed to delete script.' });
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!newUsername.trim() || !newPassword) {
      setUserNotice({ type: 'error', text: 'Enter username and password.' });
      return;
    }
    try {
      const res = await authApi.createUser(newUsername.trim(), newPassword, newRole);
      setUserNotice({ type: 'success', text: `Created ${res.user.role} account '${res.user.username}'.` });
      setNewUsername('');
      setNewPassword('');
      setNewRole('student');
      fetchUsers();
    } catch (err) {
      setUserNotice({ type: 'error', text: err.message || 'Failed to create user.' });
    }
  };

  const handleRoleChange = async (username, nextRole) => {
    try {
      await authApi.updateUserRole(username, nextRole);
      setUserNotice({ type: 'info', text: `Updated '${username}' role to ${nextRole}.` });
      fetchUsers();
    } catch (err) {
      setUserNotice({ type: 'error', text: err.message || 'Failed to update role.' });
    }
  };

  const handleDeleteUser = async (username) => {
    if (!window.confirm(`Delete user '${username}'?`)) return;
    try {
      await authApi.deleteUser(username);
      setUserNotice({ type: 'info', text: `Deleted user '${username}'.` });
      fetchUsers();
    } catch (err) {
      setUserNotice({ type: 'error', text: err.message || 'Failed to delete user.' });
    }
  };

  if (authLoading) {
    return (
      <div className="access-denied glass-panel">
        <Loader2 size={44} className="spinner" />
        <h2>Checking Session &amp; Permissions...</h2>
      </div>
    );
  }

  if (!adminEnabled) {
    return (
      <div className="access-denied glass-panel">
        <ShieldAlert size={64} className="error-icon" />
        <h2>Studio Disabled in Production</h2>
        <p>Admin &amp; Instructor script studio features are disabled on this public deployment.</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: '/admin' }} />;
  }

  if (!canAccessStudio) {
    return (
      <div className="access-denied glass-panel">
        <ShieldAlert size={64} className="error-icon" />
        <h2>403 — Insufficient Permissions</h2>
        <p>
          Signed in as <strong>{user?.username}</strong> (role: <code>{role}</code>). Only <strong>Instructor</strong> and <strong>Admin</strong> roles can access Script Studio.
        </p>
      </div>
    );
  }

  const isDemod = targetCategory === 'demodulation';
  const publishedCount = folderScripts.filter((s) => s.published).length;

  return (
    <div className="page-shell admin-shell">
      <div className="page-header glass-panel">
        <div className="page-header-top">
          <div className="page-header-copy">
            <div className="studio-header-badges">
              <span className="eyebrow-badge">
                <Zap size={13} /> {isAdmin ? 'Admin Console' : 'Instructor Studio'}
              </span>
              <span className={`role-access-badge role-${role}`}>
                <Shield size={12} /> {isAdmin ? 'Role: Admin (Full Publish & Users)' : 'Role: Instructor (Test & Draft Only)'}
              </span>
            </div>
            <h2>
              <Code className="inline-icon" /> Script Studio &amp; <span className="text-gradient">Publisher</span>
            </h2>
            <p className="page-subtitle">
              Scripts placed in <code>simulations/</code> or <code>demodulations/</code> stay hidden as Drafts until you explicitly click <strong>Publish</strong>.
            </p>
          </div>

          {isAdmin && (
            <div className="upload-panel glass-panel">
              <div className="scripts-section-header">
                <div className="scripts-section-title" style={{ marginBottom: 0 }}>
                  <Users size={16} /> Users &amp; Roles ({usersList.length})
                </div>
              </div>

              <form className="user-create-form" onSubmit={handleCreateUser}>
                <input
                  type="text"
                  className="user-input"
                  placeholder="Username"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                />
                <input
                  type="password"
                  className="user-input"
                  placeholder="Password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
                <div className="user-create-row">
                  <select
                    className="user-role-select"
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value)}
                  >
                    <option value="student">student</option>
                    <option value="instructor">instructor</option>
                    <option value="admin">admin</option>
                  </select>
                  <button type="submit" className="btn btn-outline btn-xs">
                    <UserPlus size={14} /> Add User
                  </button>
                </div>
              </form>

              {userNotice && (
                <div className={`admin-notice notice-${userNotice.type}`}>
                  {userNotice.text}
                </div>
              )}

              <div className="scripts-list">
                {usersList.map((u) => {
                  const isSelf = u.username === user?.username;
                  return (
                    <div key={u.username} className="user-role-item">
                      <span className="user-item-name">
                        {u.username}
                        {isSelf && <small className="self-tag"> (you)</small>}
                      </span>
                      <div className="user-item-controls">
                        <select
                          className="user-role-select compact"
                          value={u.role}
                          disabled={isSelf}
                          onChange={(e) => handleRoleChange(u.username, e.target.value)}
                          title={isSelf ? 'Cannot change your own role' : 'Change role'}
                        >
                          <option value="student">student</option>
                          <option value="instructor">instructor</option>
                          <option value="admin">admin</option>
                        </select>
                        {!isSelf && (
                          <button
                            type="button"
                            className="script-action-btn delete"
                            onClick={() => handleDeleteUser(u.username)}
                            title={`Delete ${u.username}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="tabs" role="tablist" aria-label="Target script directory">
          <button
            className={`tab-btn ${!isDemod ? 'active' : ''}`}
            onClick={() => handleCategorySwitch('modulation')}
          >
            <Activity size={15} style={{ verticalAlign: '-2px', marginRight: '6px' }} />
            Modulation Scripts (simulations/)
          </button>
          <button
            className={`tab-btn ${isDemod ? 'active' : ''}`}
            onClick={() => handleCategorySwitch('demodulation')}
          >
            <GitBranch size={15} style={{ verticalAlign: '-2px', marginRight: '6px' }} />
            Demodulation Scripts (demodulations/)
          </button>
        </div>
      </div>

      <div className="admin-grid">
        <div className="sidebar-cluster">
          <div className="upload-panel glass-panel">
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

            {!editorMode ? (
              <div className="drop-zone" onClick={() => fileInputRef.current?.click()}>
                <UploadCloud size={40} className="upload-icon" />
                <p className={`upload-text ${file ? 'has-file' : ''}`}>
                  {file ? file.name : `Click to upload a ${targetCategory} .py script`}
                </p>
                {!file && (
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', opacity: 0.7 }}>
                    Target: backend/{isDemod ? 'demodulations' : 'simulations'}/
                  </span>
                )}
                <input type="file" accept=".py" ref={fileInputRef} style={{ display: 'none' }} onChange={handleFileChange} />
              </div>
            ) : (
              <div className="code-editor-container">
                <div className="editor-toolbar">
                  <input
                    type="text"
                    className="filename-input"
                    placeholder={isDemod ? 'Filename (e.g. pam.py)' : 'Filename (e.g. pam.py)'}
                    value={editorFilename}
                    onChange={(e) => setEditorFilename(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-outline btn-xs template-btn"
                    onClick={handleLoadTemplate}
                    title={`Load ${targetCategory} starter template`}
                  >
                    <FilePlus2 size={14} /> Template
                  </button>
                </div>
                <textarea
                  className="code-textarea"
                  placeholder={
                    isDemod
                      ? '# Click "Template" above to load the step-by-step demodulation starter script...'
                      : '# Click "Template" above or paste your Python modulation script here...'
                  }
                  value={editorCode}
                  onChange={(e) => setEditorCode(e.target.value)}
                  spellCheck="false"
                />
              </div>
            )}

            <div className="action-buttons">
              <button
                className="btn btn-primary execute-btn"
                onClick={executeCustomScript}
                disabled={!canExecute || loading}
              >
                {loading ? <Loader2 size={17} className="spinner" /> : <Play size={17} />}
                Test Script
              </button>

              <div className="action-buttons-row">
                <button
                  className="btn btn-outline execute-btn"
                  onClick={handleSaveDraft}
                  disabled={!canExecute || savingDraft}
                >
                  {savingDraft ? <Loader2 size={16} className="spinner" /> : <Save size={16} />}
                  Save Draft
                </button>
                <button
                  className="btn btn-outline execute-btn"
                  onClick={handlePublish}
                  disabled={!canPublish || !canExecute || publishing}
                  title={canPublish ? 'Save and publish to students' : 'Admin role required to publish'}
                  style={{ borderColor: 'var(--success)', color: 'var(--success)' }}
                >
                  {publishing ? <Loader2 size={16} className="spinner" /> : <Globe size={16} />}
                  Publish
                </button>
              </div>
            </div>

            {statusNotice && (
              <div className={`admin-notice notice-${statusNotice.type}`}>
                {statusNotice.text}
              </div>
            )}
          </div>

          <div className="upload-panel glass-panel">
            <div className="scripts-section-header">
              <div className="scripts-section-title" style={{ marginBottom: 0 }}>
                <FileCode size={16} /> Scripts in Folder ({folderScripts.length})
              </div>
              <span className="chart-section-tag">{publishedCount} published</span>
            </div>

            <div className="scripts-list">
              {folderScripts.length === 0 ? (
                <div className="no-scripts">No {targetCategory} scripts in folder yet.</div>
              ) : (
                folderScripts.map((script) => (
                  <div
                    key={script.name}
                    className={`active-script-item ${script.published ? 'is-published' : 'is-draft'}`}
                  >
                    <div className="script-item-info">
                      <span className="script-name">{script.name}.py</span>
                      <span className={`script-status-pill ${script.published ? 'published' : 'draft'}`}>
                        {script.published ? 'Published' : 'Draft'}
                      </span>
                    </div>
                    <div className="script-actions">
                      {canPublish && (
                        <button
                          className={`script-action-btn ${script.published ? 'unpublish' : 'publish'}`}
                          onClick={() => handleTogglePublish(script)}
                          title={script.published ? 'Unpublish (hide from students)' : 'Publish to students'}
                        >
                          {script.published ? <EyeOff size={15} /> : <Globe size={15} />}
                        </button>
                      )}
                      <button
                        className="script-action-btn edit"
                        onClick={() => handleEditScript(script.name)}
                        title="Edit this script"
                      >
                        <Edit size={15} />
                      </button>
                      {canPublish && (
                        <button
                          className="script-action-btn delete"
                          onClick={() => handleDeleteScript(script.name)}
                          title="Delete this script"
                        >
                          <Trash2 size={15} />
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {isAdmin && (
            <div className="upload-panel glass-panel">
              <div className="scripts-section-header">
                <div className="scripts-section-title" style={{ marginBottom: 0 }}>
                  <Users size={16} /> Users &amp; Roles ({usersList.length})
                </div>
              </div>

              <form className="user-create-form" onSubmit={handleCreateUser}>
                <input
                  type="text"
                  className="user-input"
                  placeholder="Username"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                />
                <input
                  type="password"
                  className="user-input"
                  placeholder="Password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
                <div className="user-create-row">
                  <select
                    className="user-role-select"
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value)}
                  >
                    <option value="student">student</option>
                    <option value="instructor">instructor</option>
                    <option value="admin">admin</option>
                  </select>
                  <button type="submit" className="btn btn-outline btn-xs">
                    <UserPlus size={14} /> Add User
                  </button>
                </div>
              </form>

              {userNotice && (
                <div className={`admin-notice notice-${userNotice.type}`}>
                  {userNotice.text}
                </div>
              )}

              <div className="scripts-list">
                {usersList.map((u) => {
                  const isSelf = u.username === user?.username;
                  return (
                    <div key={u.username} className="user-role-item">
                      <span className="user-item-name">
                        {u.username}
                        {isSelf && <small className="self-tag"> (you)</small>}
                      </span>
                      <div className="user-item-controls">
                        <select
                          className="user-role-select compact"
                          value={u.role}
                          disabled={isSelf}
                          onChange={(e) => handleRoleChange(u.username, e.target.value)}
                          title={isSelf ? 'Cannot change your own role' : 'Change role'}
                        >
                          <option value="student">student</option>
                          <option value="instructor">instructor</option>
                          <option value="admin">admin</option>
                        </select>
                        {!isSelf && (
                          <button
                            type="button"
                            className="script-action-btn delete"
                            onClick={() => handleDeleteUser(u.username)}
                            title={`Delete ${u.username}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="results-cluster">
          <div className="terminal-panel glass-panel">
            <div className="terminal-header">
              <Terminal size={14} /> stdout / stderr console
            </div>
            <div className="terminal-body">
              {!output && !loading && <span style={{ color: '#475569' }}>Awaiting script execution...</span>}
              {loading && (
                <span style={{ color: '#6366F1' }} className="blink">
                  ⚡ Allocating execution environment...
                </span>
              )}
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
                <BarChart2 size={14} /> Signal Visualization Preview
              </div>
              <div style={{ padding: '20px' }}>
                <ResponsiveContainer width="100%" height={340}>
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                    <XAxis dataKey="time" stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} />
                    <YAxis stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'var(--card-bg)',
                        border: '1px solid var(--accent-primary)',
                        borderRadius: '12px',
                        color: 'var(--text-primary)',
                        boxShadow: '0 8px 24px var(--shadow-color)',
                      }}
                      itemStyle={{ color: 'var(--accent-secondary)', fontWeight: 600 }}
                    />
                    <Line type="monotone" dataKey="Signal" stroke="var(--accent-secondary)" dot={false} strokeWidth={2} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {demodPreviewSteps && (
            <div className="custom-chart glass-panel">
              <div className="terminal-header chart-header">
                <GitBranch size={14} /> Demodulation Steps Preview ({demodPreviewSteps.length} Stages)
              </div>
              <div className="demod-preview-list">
                {demodPreviewSteps.map((step) => {
                  const previewData = (step.x || []).map((xv, i) => {
                    const row = { x: xv };
                    (step.series || []).forEach((s) => {
                      row[s.key] = s.data?.[i] ?? null;
                    });
                    return row;
                  });
                  return (
                    <div key={step.id || step.step_number} className="demod-preview-card">
                      <div className="demod-preview-meta">
                        <strong>
                          Step {step.step_number}: {step.title}
                        </strong>
                        <span className="chart-section-tag">{step.block_label}</span>
                      </div>
                      <ResponsiveContainer width="100%" height={200}>
                        <LineChart data={previewData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
                          <XAxis dataKey="x" stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} />
                          <YAxis stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} width={40} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: 'var(--card-bg)',
                              border: '1px solid var(--accent-primary)',
                              borderRadius: '10px',
                              color: 'var(--text-primary)',
                            }}
                          />
                          <Legend />
                          {(step.series || []).map((s) => (
                            <Line
                              key={s.key}
                              type={s.type || 'monotone'}
                              dataKey={s.key}
                              name={s.name}
                              stroke={s.color || 'var(--accent-primary)'}
                              strokeDasharray={s.dashed ? '5 5' : undefined}
                              dot={false}
                              strokeWidth={2}
                              isAnimationActive={false}
                            />
                          ))}
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdminPanel;
