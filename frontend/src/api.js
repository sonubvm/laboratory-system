const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });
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

export const api = {
  getDashboard: () => request('/dashboard'),
  getSettings: () => request('/settings'),
  updateSettings: (data) => request('/settings', { method: 'PUT', body: JSON.stringify(data) }),

  listDoctors: () => request('/doctors'),
  createDoctor: (data) => request('/doctors', { method: 'POST', body: JSON.stringify(data) }),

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
