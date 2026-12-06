import React, { useEffect, useState } from 'react';
import { api } from './api';
import MachineView from './components/MachineView';
import ReportEditorModal from './components/ReportEditorModal';
import ReportPrintView from './components/ReportPrintView';
import SettingsView from './components/SettingsView';
import TestMasterView from './components/TestMasterView';

export default function App() {
  const [tab, setTab] = useState('reports');
  const [dashboard, setDashboard] = useState(null);
  const [reports, setReports] = useState([]);
  const [panels, setPanels] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [settings, setSettings] = useState(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const [editingReport, setEditingReport] = useState(undefined); // undefined=closed, null=new, obj=edit
  const [printReport, setPrintReport] = useState(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const selectTab = (nextTab) => {
    setTab(nextTab);
    setMobileNavOpen(false);
  };

  const loadCore = async () => {
    const [dash, reps, pns, docs, sets] = await Promise.all([
      api.getDashboard(),
      api.listReports(search, statusFilter),
      api.listPanels(),
      api.listDoctors(),
      api.getSettings(),
    ]);
    setDashboard(dash);
    setReports(reps);
    setPanels(pns);
    setDoctors(docs);
    setSettings(sets);
  };

  useEffect(() => {
    loadCore();
  }, []);

  useEffect(() => {
    api.listReports(search, statusFilter).then(setReports).catch(() => {});
  }, [search, statusFilter]);

  const openReportEditor = async (repId) => {
    const full = await api.getReport(repId);
    setEditingReport(full);
  };

  const openPrintPreview = async (repOrId) => {
    const full = typeof repOrId === 'object' ? repOrId : await api.getReport(repOrId);
    setEditingReport(undefined);
    setPrintReport(full);
    setTab('print');
  };

  return (
    <div className="app-shell">
      <aside className="sidebar no-print">
        <div className="brand">
          <div>
            <h1>Dynamic LIS Pro</h1>
            <span>Lab Reports &amp; Machine Bridge</span>
          </div>
          <button
            type="button"
            className="mobile-menu-toggle"
            onClick={() => setMobileNavOpen((prev) => !prev)}
          >
            {mobileNavOpen ? '✕ Close' : '☰ Menu'}
          </button>
        </div>

        <div className={`nav-links ${mobileNavOpen ? 'open' : ''}`}>
          <button className={`nav-btn ${tab === 'dashboard' ? 'active' : ''}`} onClick={() => selectTab('dashboard')}>
            Dashboard
          </button>
          <button className={`nav-btn ${tab === 'reports' ? 'active' : ''}`} onClick={() => selectTab('reports')}>
            Patient Reports
          </button>
          <button className={`nav-btn ${tab === 'master' ? 'active' : ''}`} onClick={() => selectTab('master')}>
            Test Master (Dynamic)
          </button>
          <button className={`nav-btn ${tab === 'machines' ? 'active' : ''}`} onClick={() => selectTab('machines')}>
            Machine Connect &amp; Logs
          </button>
          <button className={`nav-btn ${tab === 'settings' ? 'active' : ''}`} onClick={() => selectTab('settings')}>
            Lab &amp; Print Settings
          </button>
        </div>

        <div className="sidebar-footer">
          <div>Local Server Mode</div>
          <div style={{ color: '#4ade80', marginTop: 4 }}>● Machine Listener Active</div>
        </div>
      </aside>

      <main className="main-area">
        {tab === 'dashboard' && dashboard && (
          <div>
            <div className="topbar">
              <div>
                <h2>Laboratory Dashboard</h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  Live overview of patient reports &amp; connected blood analyzers
                </span>
              </div>
              <button className="btn" onClick={() => setEditingReport(null)}>
                + New Patient Report
              </button>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-label">Total Reports</div>
                <div className="stat-value">{dashboard.total_reports}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Pending / In Progress</div>
                <div className="stat-value" style={{ color: '#d97706' }}>{dashboard.pending_reports}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Verified / Ready</div>
                <div className="stat-value" style={{ color: '#16a34a' }}>{dashboard.verified_reports}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Dynamic Test Panels</div>
                <div className="stat-value">{dashboard.total_panels}</div>
              </div>
            </div>

            <div className="card">
              <h4 style={{ marginTop: 0 }}>Connected Machine Listeners</h4>
              <div className="table-scroll">
                <table className="data-table">
                <thead>
                  <tr>
                    <th>Analyzer</th>
                    <th>Protocol</th>
                    <th>Port / COM</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(dashboard.machines || []).map((m) => (
                    <tr key={m.id}>
                      <td><strong>{m.name}</strong></td>
                      <td>{m.protocol}</td>
                      <td>{m.protocol.endsWith('_TCP') ? `TCP :${m.port}` : m.serial_port}</td>
                      <td>
                        <span className={`badge ${m.live_status?.startsWith('Listening') || m.live_status?.startsWith('Connected') ? 'green' : 'amber'}`}>
                          {m.live_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'reports' && (
          <div>
            <div className="topbar">
              <div>
                <h2>Patient Reports &amp; Entry</h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  Patient registration, machine auto-sync, aur dynamic report entry &amp; printing
                </span>
              </div>
              <button className="btn" onClick={() => setEditingReport(null)}>
                + New Patient Report
              </button>
            </div>

            <div className="card" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                style={{ flex: '1 1 220px', minWidth: 0 }}
                placeholder="Search Lab No., Patient Name, Doctor..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                style={{ flex: '0 1 200px', minWidth: 140 }}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All Statuses</option>
                <option value="PENDING">PENDING</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="VERIFIED">VERIFIED</option>
                <option value="PRINTED">PRINTED</option>
              </select>
            </div>

            <div className="card">
              <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Lab No.</th>
                    <th>Patient Name</th>
                    <th>Age / Sex</th>
                    <th>Ref. by Dr.</th>
                    <th>Selected Tests</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((r) => (
                    <tr key={r.id}>
                      <td><strong>{r.lab_no}</strong></td>
                      <td><strong>{r.patient_name}</strong></td>
                      <td>{r.age_value} {r.age_unit} / {r.sex}</td>
                      <td>{r.ref_doctor}</td>
                      <td>
                        {(r.panel_names || []).map((pn, i) => (
                          <span key={i} className="badge blue" style={{ marginRight: 4, marginBottom: 2 }}>
                            {pn}
                          </span>
                        ))}
                      </td>
                      <td>
                        <span className={`badge ${r.status === 'VERIFIED' || r.status === 'PRINTED' ? 'green' : r.status === 'IN_PROGRESS' ? 'blue' : 'amber'}`}>
                          {r.status}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          <button className="btn sm" onClick={() => openReportEditor(r.id)}>
                            Enter / Edit
                          </button>
                          <button className="btn success sm" onClick={() => openPrintPreview(r.id)}>
                            Print / PDF
                          </button>
                          <button
                            className="btn danger sm"
                            onClick={async () => {
                              if (window.confirm(`Delete Lab No. ${r.lab_no} (${r.patient_name})?`)) {
                                await api.deleteReport(r.id);
                                await loadCore();
                              }
                            }}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                  {reports.length === 0 && (
                    <tr>
                      <td colSpan={7} style={{ color: '#64748b' }}>
                        No patient reports found. Click &quot;+ New Patient Report&quot; to add one.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'master' && <TestMasterView panels={panels} onRefresh={loadCore} />}

        {tab === 'machines' && <MachineView panels={panels} onRefreshDashboard={loadCore} />}

        {tab === 'settings' && <SettingsView settings={settings} onSaved={(s) => setSettings(s)} />}

        {tab === 'print' && (
          <ReportPrintView
            report={printReport}
            settings={settings}
            onBack={() => setTab('reports')}
          />
        )}
      </main>

      {editingReport !== undefined && (
        <ReportEditorModal
          report={editingReport}
          allPanels={panels}
          doctors={doctors}
          onClose={() => setEditingReport(undefined)}
          onSaved={async (saved) => {
            setEditingReport(saved);
            await loadCore();
          }}
          onOpenPrint={(saved) => openPrintPreview(saved)}
        />
      )}
    </div>
  );
}
