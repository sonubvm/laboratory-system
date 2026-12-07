const API_BASE = '/api';
const TOKEN_KEY = 'lis_auth_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setStoredToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

let onUnauthorized = null;
export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn;
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });
  if (res.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
    setStoredToken('');
    if (onUnauthorized) onUnauthorized();
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export function getReportPdfUrl(reportId, download = true) {
  const token = encodeURIComponent(getStoredToken());
  return `${API_BASE}/reports/${reportId}/pdf?download=${download ? 1 : 0}&token=${token}`;
}

export const api = {
  register: (data) => request('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: (data) => request('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  me: () => request('/auth/me'),

  getDashboard: () => request('/dashboard'),
  getSettings: () => request('/settings'),
  updateSettings: (data) => request('/settings', { method: 'PUT', body: JSON.stringify(data) }),
  exportBackup: () => request('/backup/export'),
  importBackup: (data) => request('/backup/import', { method: 'POST', body: JSON.stringify(data) }),

  listDoctors: (fromDate = '', toDate = '') => {
    const p = new URLSearchParams();
    if (fromDate) p.set('from_date', fromDate);
    if (toDate) p.set('to_date', toDate);
    return request(`/doctors?${p.toString()}`);
  },
  createDoctor: (data) => request('/doctors', { method: 'POST', body: JSON.stringify(data) }),
  updateDoctor: (id, data) => request(`/doctors/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteDoctor: (id) => request(`/doctors/${id}`, { method: 'DELETE' }),
  getDoctorLedger: (id, fromDate = '', toDate = '') => {
    const p = new URLSearchParams();
    if (fromDate) p.set('from_date', fromDate);
    if (toDate) p.set('to_date', toDate);
    return request(`/doctors/${id}/ledger?${p.toString()}`);
  },
  recordDoctorPayout: (id, data) =>
    request(`/doctors/${id}/payouts`, { method: 'POST', body: JSON.stringify(data) }),

  getBillingLedger: (fromDate = '', toDate = '', paymentMode = '') => {
    const p = new URLSearchParams();
    if (fromDate) p.set('from_date', fromDate);
    if (toDate) p.set('to_date', toDate);
    if (paymentMode) p.set('payment_mode', paymentMode);
    return request(`/billing?${p.toString()}`);
  },
  collectDue: (reportId, amount, paymentMode = 'CASH') =>
    request(`/reports/${reportId}/collect-due`, {
      method: 'POST',
      body: JSON.stringify({ amount, payment_mode: paymentMode }),
    }),

  listPanels: () => request('/panels'),
  createPanel: (data) => request('/panels', { method: 'POST', body: JSON.stringify(data) }),
  updatePanel: (id, data) => request(`/panels/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deletePanel: (id) => request(`/panels/${id}`, { method: 'DELETE' }),
  upsertParameter: (panelId, data) => request(`/panels/${panelId}/parameters`, { method: 'POST', body: JSON.stringify(data) }),
  deleteParameter: (paramId) => request(`/parameters/${paramId}`, { method: 'DELETE' }),

  listReports: (search = '', status = '') => {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (status) params.set('status', status);
    return request(`/reports?${params.toString()}`);
  },
  getReport: (id) => request(`/reports/${id}`),
  createReport: (data) => request('/reports', { method: 'POST', body: JSON.stringify(data) }),
  updateReport: (id, data) => request(`/reports/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteReport: (id) => request(`/reports/${id}`, { method: 'DELETE' }),

  listMachines: () => request('/machines'),
  createMachine: (data) => request('/machines', { method: 'POST', body: JSON.stringify(data) }),
  updateMachine: (id, data) => request(`/machines/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteMachine: (id) => request(`/machines/${id}`, { method: 'DELETE' }),

  listMappings: () => request('/machine-mappings'),
  createMapping: (data) => request('/machine-mappings', { method: 'POST', body: JSON.stringify(data) }),
  deleteMapping: (id) => request(`/machine-mappings/${id}`, { method: 'DELETE' }),

  listMachineLogs: () => request('/machine-logs?limit=50'),
  attachMachineLog: (logId, labNo) =>
    request(`/machine-logs/${logId}/attach`, { method: 'POST', body: JSON.stringify({ lab_no: labNo }) }),
  simulateMachine: (data) => request('/machines/simulate', { method: 'POST', body: JSON.stringify(data) }),
};
