import React, { useEffect, useState } from 'react';
import { api, getStoredToken, setStoredToken, setUnauthorizedHandler } from './api';
import AuthView from './components/AuthView';
import BillingView from './components/BillingView';
import DoctorsView from './components/DoctorsView';
import MachineView from './components/MachineView';
import ReceiptPrintView from './components/ReceiptPrintView';
import ReportEditorModal from './components/ReportEditorModal';
import ReportPrintView from './components/ReportPrintView';
import SettingsView from './components/SettingsView';
import TestMasterView from './components/TestMasterView';

export default function App() {
  const [user, setUser] = useState(null);
  const [dbMode, setDbMode] = useState('');
  const [authChecking, setAuthChecking] = useState(true);

  const [tab, setTab] = useState('dashboard');
  const [dashboard, setDashboard] = useState(null);
  const [reports, setReports] = useState([]);
  const [panels, setPanels] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [settings, setSettings] = useState(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const [editingReport, setEditingReport] = useState(undefined);
  const [printReport, setPrintReport] = useState(null);
  const [receiptReport, setReceiptReport] = useState(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const selectTab = (nextTab) => {
    setTab(nextTab);
    setMobileNavOpen(false);
  };

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
      setDashboard(null);
    });
    const token = getStoredToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .me()
      .then((res) => {
        setUser(res.user);
        setDbMode(res.db_mode || '');
      })
      .catch(() => {
        setStoredToken('');
        setUser(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  const loadCore = async () => {
    if (!user) return;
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
    setDbMode(dash.db_mode || '');
  };

  useEffect(() => {
    if (user) {
      loadCore();
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      api.listReports(search, statusFilter).then(setReports).catch(() => {});
    }
  }, [search, statusFilter, user]);

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch {
      // ignore
    }
    setStoredToken('');
    setUser(null);
    setEditingReport(undefined);
    setPrintReport(null);
    setReceiptReport(null);
  };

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

  const openReceiptPreview = async (repOrId) => {
    const full = typeof repOrId === 'object' ? repOrId : await api.getReport(repOrId);
    setEditingReport(undefined);
    setReceiptReport(full);
    setTab('receipt');
  };

  if (authChecking) {
    return (
      <div className="auth-shell">
        <div className="card">Loading Dynamic LIS Pro...</div>
      </div>
    );
  }

  if (!user) {
    return (
      <AuthView
        onAuthenticated={(loggedInUser) => {
          setUser(loggedInUser);
          setTab('dashboard');
        }}
      />
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar no-print">
        <div className="brand">
          <div>
            <h1>{settings?.lab_name || user.lab_name || 'Dynamic LIS Pro'}</h1>
            <span>@{user.username} • {user.full_name}</span>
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
          <button className={`nav-btn ${tab === 'doctors' ? 'active' : ''}`} onClick={() => selectTab('doctors')}>
            Doctors &amp; Commission
          </button>
          <button className={`nav-btn ${tab === 'billing' ? 'active' : ''}`} onClick={() => selectTab('billing')}>
            Billing &amp; Collection
          </button>
          <button className={`nav-btn ${tab === 'master' ? 'active' : ''}`} onClick={() => selectTab('master')}>
            Test Master &amp; Rates
          </button>
          <button className={`nav-btn ${tab === 'machines' ? 'active' : ''}`} onClick={() => selectTab('machines')}>
            Machine Connect &amp; Logs
          </button>
          <button className={`nav-btn ${tab === 'settings' ? 'active' : ''}`} onClick={() => selectTab('settings')}>
            Settings &amp; Backup
          </button>
          <button className="nav-btn" style={{ color: '#fca5a5' }} onClick={handleLogout}>
            Logout / Switch User
          </button>
        </div>

        <div className="sidebar-footer">
          <div>{dbMode || 'Database Active'}</div>
          <div style={{ color: '#4ade80', marginTop: 4 }}>● Private User Workspace</div>
        </div>
      </aside>

      <main className="main-area">
        {tab === 'dashboard' && dashboard && (
          <div>
            <div className="topbar">
              <div>
                <h2>Laboratory Management Dashboard</h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  {settings?.lab_name || user.lab_name} • Isolated Account: @{user.username}
                </span>
              </div>
              <div className="topbar-actions">
                <button className="btn secondary" onClick={() => selectTab('doctors')}>
                  Dr. Commission Ledger
                </button>
                <button className="btn" onClick={() => setEditingReport(null)}>
                  + New Patient &amp; Bill
                </button>
              </div>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-label">Today&apos;s Patients</div>
                <div className="stat-value">{dashboard.today_patients}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  All-Time: {dashboard.total_reports}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Today&apos;s Collection</div>
                <div className="stat-value" style={{ color: '#16a34a' }}>₹{Number(dashboard.today_collection || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  Total Revenue: ₹{Number(dashboard.total_revenue || 0).toFixed(0)}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Pending Patient Dues</div>
                <div className="stat-value" style={{ color: '#dc2626' }}>₹{Number(dashboard.total_due || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  Pending Reports: {dashboard.pending_reports}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Total Dr. Commission</div>
                <div className="stat-value" style={{ color: '#d97706' }}>₹{Number(dashboard.total_commission || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  Verified Reports: {dashboard.verified_reports}
                </div>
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
                    {(dashboard.machines || []).length === 0 && (
                      <tr>
                        <td colSpan={4} style={{ color: '#64748b' }}>
                          No analyzers configured in this workspace. Go to Machine Connect &amp; Logs to add one or run Simulator.
                        </td>
                      </tr>
                    )}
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
                <h2>Patient Reports, Billing &amp; Entry</h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  Dynamic patient registration, auto normal-range selection, billing &amp; A4 PDF report printing
                </span>
              </div>
              <button className="btn" onClick={() => setEditingReport(null)}>
                + New Patient &amp; Bill
              </button>
            </div>

            <div className="card" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                style={{ flex: '1 1 220px', minWidth: 0 }}
                placeholder="Search Lab No., Patient Name, Doctor, Phone..."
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
                      <th>Bill / Due</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((r) => (
                      <tr key={r.id}>
                        <td><strong>{r.lab_no}</strong></td>
                        <td>
                          <strong>{r.patient_name}</strong>
                          {r.phone && <div style={{ fontSize: 11, color: '#64748b' }}>{r.phone}</div>}
                        </td>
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
                          <strong>₹{Number(r.net_amount || 0).toFixed(0)}</strong>
                          {r.due_amount > 0 ? (
                            <div style={{ fontSize: 11, color: '#dc2626', fontWeight: 700 }}>
                              Due: ₹{Number(r.due_amount).toFixed(0)}
                            </div>
                          ) : (
                            <div style={{ fontSize: 11, color: '#16a34a' }}>{r.payment_mode}</div>
                          )}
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
                            <button className="btn secondary sm" onClick={() => openReceiptPreview(r.id)}>
                              Bill
                            </button>
                            <button className="btn success sm" onClick={() => openPrintPreview(r.id)}>
                              Report / PDF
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
                        <td colSpan={8} style={{ color: '#64748b' }}>
                          No patient reports yet. Click &quot;+ New Patient &amp; Bill&quot; to create your first report.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'doctors' && (
          <DoctorsView
            onOpenReport={(id) => openReportEditor(id)}
            onRefreshDoctors={loadCore}
          />
        )}

        {tab === 'billing' && (
          <BillingView onOpenReceipt={(id) => openReceiptPreview(id)} />
        )}

        {tab === 'master' && <TestMasterView panels={panels} onRefresh={loadCore} />}

        {tab === 'machines' && <MachineView panels={panels} onRefreshDashboard={loadCore} />}

        {tab === 'settings' && (
          <SettingsView
            user={user}
            dbMode={dbMode}
            settings={settings}
            onSaved={(s) => {
              setSettings(s);
              loadCore();
            }}
            onRestored={loadCore}
          />
        )}

        {tab === 'print' && (
          <ReportPrintView
            report={printReport}
            settings={settings}
            onBack={() => selectTab('reports')}
            onOpenReceipt={(rep) => openReceiptPreview(rep)}
          />
        )}

        {tab === 'receipt' && (
          <ReceiptPrintView
            report={receiptReport}
            settings={settings}
            onBack={() => selectTab('reports')}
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
          onOpenReceipt={(saved) => openReceiptPreview(saved)}
          onDoctorAdded={loadCore}
        />
      )}
    </div>
  );
}
