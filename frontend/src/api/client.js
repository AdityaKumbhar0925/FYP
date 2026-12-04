const API_ORIGIN = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
const AUTH_TOKEN_KEY = 'commlearn_admin_token';

export function getAdminToken() {
  try {
    return sessionStorage.getItem(AUTH_TOKEN_KEY) || '';
  } catch {
    return '';
  }
}

export function setAdminToken(token) {
  try {
    sessionStorage.setItem(AUTH_TOKEN_KEY, token);
  } catch {
    // Ignore storage quota errors
  }
}

export function clearAdminToken() {
  try {
    sessionStorage.removeItem(AUTH_TOKEN_KEY);
  } catch {
    // Ignore storage errors
  }
}

async function requestJson(path, options = {}) {
  const { auth = false, headers: customHeaders = {}, ...fetchOptions } = options;
  const headers = { ...customHeaders };

  if (auth) {
    const token = getAdminToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const response = await fetch(`${API_ORIGIN}${path}`, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401 && auth) {
      clearAdminToken();
    }
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) detail = errBody.detail;
      else if (errBody?.error) detail = errBody.error;
    } catch {
      // Response wasn't JSON
    }
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }

  return response.json();
}

function postJson(path, body, options = {}) {
  return requestJson(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    body: JSON.stringify(body),
    ...options,
  });
}

function patchJson(path, body, options = {}) {
  return requestJson(path, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    body: JSON.stringify(body),
    ...options,
  });
}

export const signalsApi = {
  list: () => requestJson('/api/signals/list'),
  getCustomSchema: (scriptName) =>
    requestJson(`/api/signals/custom/${encodeURIComponent(scriptName)}/schema`),
  runStandard: (signalType, params) =>
    postJson(`/api/signals/${encodeURIComponent(signalType)}`, params),
  runCustom: (scriptName, params) =>
    postJson(`/api/signals/custom/${encodeURIComponent(scriptName)}`, params),
};

export const demodApi = {
  listSchemes: () => requestJson('/api/demodulate/schemes'),
  run: (scheme, params, seed) =>
    postJson(`/api/demodulate/${encodeURIComponent(scheme)}`, { params, seed }),
};

export const authApi = {
  getStatus: () => requestJson('/api/auth/status'),
  login: (username, password) =>
    postJson('/api/auth/login', { username, password }),
  register: (username, password) =>
    postJson('/api/auth/register', { username, password }),
  me: () => requestJson('/api/auth/me', { auth: true }),
  listUsers: () => requestJson('/api/auth/users', { auth: true }),
  createUser: (username, password, role) =>
    postJson('/api/auth/users', { username, password, role }, { auth: true }),
  updateUserRole: (username, role) =>
    patchJson(`/api/auth/users/${encodeURIComponent(username)}/role`, { role }, { auth: true }),
  deleteUser: (username) =>
    requestJson(`/api/auth/users/${encodeURIComponent(username)}`, { method: 'DELETE', auth: true }),
};

export const adminApi = {
  getStatus: () => requestJson('/api/admin/status'),
  login: (username, password) =>
    postJson('/api/admin/login', { username, password }),
  me: () => requestJson('/api/admin/me', { auth: true }),
  listScripts: (category) =>
    requestJson(`/api/admin/list?category=${encodeURIComponent(category)}`, { auth: true }),
  getTemplate: (category) =>
    requestJson(`/api/admin/template?category=${encodeURIComponent(category)}`, { auth: true }),
  executeScript: (file, category, params = {}) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('params', JSON.stringify(params));
    formData.append('category', category);
    return requestJson('/api/admin/execute', { method: 'POST', body: formData, auth: true });
  },
  saveDraft: (file, category) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    return requestJson('/api/admin/save-draft', { method: 'POST', body: formData, auth: true });
  },
  publishScript: (file, category) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    return requestJson('/api/admin/publish', { method: 'POST', body: formData, auth: true });
  },
  publishExisting: (scriptName, category) =>
    requestJson(
      `/api/admin/publish-existing/${encodeURIComponent(scriptName)}?category=${encodeURIComponent(category)}`,
      { method: 'POST', auth: true }
    ),
  unpublishScript: (scriptName, category) =>
    requestJson(
      `/api/admin/unpublish/${encodeURIComponent(scriptName)}?category=${encodeURIComponent(category)}`,
      { method: 'POST', auth: true }
    ),
  getScriptCode: (scriptName, category) =>
    requestJson(
      `/api/admin/script/${encodeURIComponent(scriptName)}?category=${encodeURIComponent(category)}`,
      { auth: true }
    ),
  deleteScript: (scriptName, category) =>
    requestJson(
      `/api/admin/delete/${encodeURIComponent(scriptName)}?category=${encodeURIComponent(category)}`,
      { method: 'DELETE', auth: true }
    ),
};
