import React, { useEffect, useMemo, useState } from 'react';
import { api, getStoredToken, setStoredToken, setUnauthorizedHandler } from './api';
import AuthView from './components/AuthView';
import BillingView from './components/BillingView';
import DoctorsView from './components/DoctorsView';
import MISReportsView from './components/MISReportsView';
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
  const [misSubTab, setMisSubTab] = useState('date_collection');
  const [masterSubTab, setMasterSubTab] = useState('master');
  const [settingsSubTab, setSettingsSubTab] = useState('profile');

  const [dashboard, setDashboard] = useState(null);
  const [reports, setReports] = useState([]);
  const [panels, setPanels] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [microbiology, setMicrobiology] = useState([]);
  const [staffUsers, setStaffUsers] = useState([]);
  const [settings, setSettings] = useState(null);

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [panelTypeFilter, setPanelTypeFilter] = useState('');

  const [editingReport, setEditingReport] = useState(undefined);
  const [editorInitialType, setEditorInitialType] = useState('');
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
    const [dash, reps, pns, docs, comps, mb, staff, sets] = await Promise.all([
      api.getDashboard(),
      api.listReports(search, statusFilter, panelTypeFilter),
      api.listPanels(),
      api.listDoctors(),
      api.listCompanies().catch(() => []),
      api.listMicrobiology().catch(() => []),
      api.listStaffUsers().catch(() => []),
      api.getSettings(),
    ]);
    setDashboard(dash);
    setReports(reps);
    setPanels(pns);
    setDoctors(docs);
    setCompanies(comps);
    setMicrobiology(mb);
    setStaffUsers(staff);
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
      api.listReports(search, statusFilter, panelTypeFilter).then(setReports).catch(() => {});
    }
  }, [search, statusFilter, panelTypeFilter, user]);

  const openNewReport = (type = '') => {
    setEditorInitialType(type);
    setEditingReport(null);
  };

  const openReportEditor = async (repId) => {
    const full = await api.getReport(repId);
    setEditorInitialType('');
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

  // Desktop Pathology Software Keyboard Shortcuts (F1..F12, Ctrl+F1)
  useEffect(() => {
    if (!user) return undefined;
    const onKeyDown = (e) => {
      if (e.ctrlKey && e.key === 'F1') {
        e.preventDefault();
        setMasterSubTab('order');
        selectTab('master');
        return;
      }
      if (e.key === 'F1') {
        e.preventDefault();
        setMasterSubTab('master');
        selectTab('master');
      } else if (e.key === 'F2') {
        e.preventDefault();
        openNewReport('');
      } else if (e.key === 'F3') {
        e.preventDefault();
        setPanelTypeFilter('');
        selectTab('reports');
      } else if (e.key === 'F4') {
        e.preventDefault();
        selectTab('doctors');
      } else if (e.key === 'F6') {
        e.preventDefault();
        setPanelTypeFilter('HISTOPATHOLOGY');
        selectTab('reports');
      } else if (e.key === 'F7') {
        e.preventDefault();
        setPanelTypeFilter('CULTURE');
        selectTab('reports');
      } else if (e.key === 'F8') {
        e.preventDefault();
        setPanelTypeFilter('NARRATIVE');
        selectTab('reports');
      } else if (e.key === 'F9') {
        e.preventDefault();
        setMasterSubTab('master');
        selectTab('master');
      } else if (e.key === 'F11') {
        e.preventDefault();
        setMisSubTab('due_receive');
        selectTab('mis');
      } else if (e.key === 'F12') {
        e.preventDefault();
        setMisSubTab('user_collection');
        selectTab('mis');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [user]);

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

  const todayReports = useMemo(() => {
    const todayIso = new Date().toISOString().slice(0, 10);
    return reports.filter((r) => (r.report_date_iso || '') === todayIso);
  }, [reports]);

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
            Dashboard &amp; Daily Status
          </button>
          <button
            className={`nav-btn ${tab === 'reports' && !panelTypeFilter ? 'active' : ''}`}
            onClick={() => {
              setPanelTypeFilter('');
              selectTab('reports');
            }}
          >
            Patient Reports (F3)
          </button>
          <button
            className={`nav-btn ${tab === 'reports' && panelTypeFilter === 'HISTOPATHOLOGY' ? 'active' : ''}`}
            onClick={() => {
              setPanelTypeFilter('HISTOPATHOLOGY');
              selectTab('reports');
            }}
          >
            HP / Biopsy Test (F6)
          </button>
          <button
            className={`nav-btn ${tab === 'reports' && panelTypeFilter === 'CULTURE' ? 'active' : ''}`}
            onClick={() => {
              setPanelTypeFilter('CULTURE');
              selectTab('reports');
            }}
          >
            Culture Reports (F7)
          </button>
          <button
            className={`nav-btn ${tab === 'reports' && panelTypeFilter === 'NARRATIVE' ? 'active' : ''}`}
            onClick={() => {
              setPanelTypeFilter('NARRATIVE');
              selectTab('reports');
            }}
          >
            Others / Special (F8)
          </button>
          <button className={`nav-btn ${tab === 'mis' ? 'active' : ''}`} onClick={() => selectTab('mis')}>
            MIS Reports (F11/F12)
          </button>
          <button className={`nav-btn ${tab === 'doctors' ? 'active' : ''}`} onClick={() => selectTab('doctors')}>
            Dr. Master &amp; Comm. (F4)
          </button>
          <button className={`nav-btn ${tab === 'billing' ? 'active' : ''}`} onClick={() => selectTab('billing')}>
            Billing &amp; Collection
          </button>
          <button
            className={`nav-btn ${tab === 'master' ? 'active' : ''}`}
            onClick={() => {
              setMasterSubTab('master');
              selectTab('master');
            }}
          >
            Test Master &amp; Co. (F1)
          </button>
          <button className={`nav-btn ${tab === 'machines' ? 'active' : ''}`} onClick={() => selectTab('machines')}>
            Machine Connect &amp; Logs
          </button>
          <button
            className={`nav-btn ${tab === 'settings' ? 'active' : ''}`}
            onClick={() => {
              setSettingsSubTab('profile');
              selectTab('settings');
            }}
          >
            Utility, Profile (F5) &amp; Backup
          </button>
          <button className="nav-btn" style={{ color: '#fca5a5' }} onClick={handleLogout}>
            Logoff / Switch User
          </button>
        </div>

        <div className="sidebar-footer">
          <div>{dbMode || 'Database Active'} • FY {settings?.financial_year || '2026-27'}</div>
          <div style={{ color: '#4ade80', marginTop: 4 }}>● Private User Workspace</div>
        </div>
      </aside>

      <main className="main-area">
        {tab === 'dashboard' && dashboard && (
          <div>
            <div className="topbar">
              <div>
                <h2>Laboratory Management &amp; Daily Status</h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  {settings?.lab_name || user.lab_name} • @{user.username} • {panels.length} Active Tests
                </span>
              </div>
              <div className="topbar-actions">
                <button
                  className="btn secondary"
                  onClick={() => {
                    setMisSubTab('due_receive');
                    selectTab('mis');
                  }}
                >
                  Due Receive (F11)
                </button>
                <button
                  className="btn secondary"
                  onClick={() => {
                    setMasterSubTab('company');
                    selectTab('master');
                  }}
                >
                  Company Rates
                </button>
                <button className="btn" onClick={() => openNewReport('')}>
                  + New Pat&apos;s Details (F2)
                </button>
              </div>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-label">Today&apos;s Patients</div>
                <div className="stat-value">{dashboard.today_patients}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  Today Net Billed: ₹{Number(dashboard.today_net || 0).toFixed(0)}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Today&apos;s Collection</div>
                <div className="stat-value" style={{ color: '#16a34a' }}>₹{Number(dashboard.today_collection || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  All-Time Revenue: ₹{Number(dashboard.total_revenue || 0).toFixed(0)}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Pending Patient Dues</div>
                <div className="stat-value" style={{ color: '#dc2626' }}>₹{Number(dashboard.total_due || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  Pending Reports: {dashboard.pending_reports} • Verified: {dashboard.verified_reports}
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Total Dr. Commission</div>
                <div className="stat-value" style={{ color: '#d97706' }}>₹{Number(dashboard.total_commission || 0).toFixed(0)}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  All-Time Patients: {dashboard.total_reports}
                </div>
              </div>
            </div>

            {/* Quick Transaction & MIS Shortcuts */}
            <div className="card">
              <h4 style={{ marginTop: 0 }}>Quick Actions (Patient Transaction, MIS &amp; Master)</h4>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <button className="btn sm" onClick={() => openNewReport('')}>New Pat&apos;s Details (F2)</button>
                <button className="btn sm secondary" onClick={() => openNewReport('HISTOPATHOLOGY')}>+ New HP / Biopsy (F6)</button>
                <button className="btn sm secondary" onClick={() => openNewReport('CULTURE')}>+ New Culture C/S (F7)</button>
                <button className="btn sm secondary" onClick={() => openNewReport('NARRATIVE')}>+ New Narrative Report (F8)</button>
                <button className="btn sm secondary" onClick={() => { setMisSubTab('date_collection'); selectTab('mis'); }}>
                  Date Wise Collection
                </button>
                <button className="btn sm secondary" onClick={() => { setMisSubTab('test_collection'); selectTab('mis'); }}>
                  Test Wise Collection
                </button>
                <button className="btn sm secondary" onClick={() => { setMisSubTab('user_collection'); selectTab('mis'); }}>
                  Userwise Collection (F12)
                </button>
                <button className="btn sm secondary" onClick={() => { setMasterSubTab('order'); selectTab('master'); }}>
                  Test Order &amp; Charge (Ctrl+F1)
                </button>
                <button className="btn sm secondary" onClick={() => { setSettingsSubTab('print_util'); selectTab('settings'); }}>
                  Data BackUp
                </button>
              </div>
            </div>

            {/* Check Daily Status Table */}
            <div className="card">
              <h4 style={{ marginTop: 0 }}>Check Daily Status — Today&apos;s Patient Register ({todayReports.length})</h4>
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Lab No</th>
                      <th>Patient Name</th>
                      <th>Ref. Doctor</th>
                      <th>Tests</th>
                      <th>Net / Paid / Due</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {todayReports.map((r) => (
                      <tr key={r.id}>
                        <td><strong>{r.lab_no}</strong></td>
                        <td><strong>{r.patient_name}</strong></td>
                        <td>{r.ref_doctor}</td>
                        <td>{(r.panel_names || []).join(', ')}</td>
                        <td>
                          ₹{Number(r.net_amount || 0).toFixed(0)} / Paid: ₹{Number(r.paid_amount || 0).toFixed(0)}
                          {Number(r.due_amount || 0) > 0 && (
                            <span style={{ color: '#dc2626', fontWeight: 700, marginLeft: 6 }}>
                              (Due: ₹{Number(r.due_amount).toFixed(0)})
                            </span>
                          )}
                        </td>
                        <td>
                          <span className={`badge ${r.status === 'VERIFIED' || r.status === 'PRINTED' ? 'green' : 'amber'}`}>
                            {r.status}
                          </span>
                        </td>
                        <td>
                          <div style={{ display: 'flex', gap: 4 }}>
                            <button className="btn sm" onClick={() => openReportEditor(r.id)}>Open</button>
                            <button className="btn success sm" onClick={() => openPrintPreview(r.id)}>Print</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                    {todayReports.length === 0 && (
                      <tr>
                        <td colSpan={7} style={{ color: '#64748b' }}>
                          No patients registered today yet. Click &quot;New Pat&apos;s Details (F2)&quot; to begin.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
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
                <h2>
                  {panelTypeFilter === 'HISTOPATHOLOGY'
                    ? 'HP / Biopsy & Cytology Reports (F6)'
                    : panelTypeFilter === 'CULTURE'
                    ? 'Microbiology Culture & Sensitivity Reports (F7)'
                    : panelTypeFilter === 'NARRATIVE'
                    ? 'Others / Special Narrative Reports (F8)'
                    : 'Patient Reports, Billing & Entry (F3)'}
                </h2>
                <span style={{ color: '#64748b', fontSize: 13 }}>
                  Dynamic patient registration, Company Rate Cards, Auto Normal-Range, Billing &amp; A4 PDF Printing
                </span>
              </div>
              <div className="topbar-actions">
                {panelTypeFilter ? (
                  <button className="btn" onClick={() => openNewReport(panelTypeFilter)}>
                    + New {panelTypeFilter === 'HISTOPATHOLOGY' ? 'HP / Biopsy' : panelTypeFilter === 'CULTURE' ? 'Culture' : 'Other'} Report
                  </button>
                ) : (
                  <button className="btn" onClick={() => openNewReport('')}>
                    + New Pat&apos;s Details (F2)
                  </button>
                )}
              </div>
            </div>

            <div className="card" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', padding: 10 }}>
              {[
                ['', 'All Reports (F3)'],
                ['STANDARD', 'Routine Pathology'],
                ['HISTOPATHOLOGY', 'HP Test (F6)'],
                ['CULTURE', 'Culture Reports (F7)'],
                ['NARRATIVE', 'Others Reports (F8)'],
              ].map(([val, lbl]) => (
                <button
                  key={val || 'ALL'}
                  type="button"
                  className={`btn sm ${panelTypeFilter === val ? '' : 'secondary'}`}
                  onClick={() => setPanelTypeFilter(val)}
                >
                  {lbl}
                </button>
              ))}
            </div>

            <div className="card" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                style={{ flex: '1 1 220px', minWidth: 0 }}
                placeholder="Search Lab No., Patient Name, Doctor, Company, Phone..."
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
                      <th>Ref. Dr / Company</th>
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
                        <td>
                          <div>{r.ref_doctor}</div>
                          {r.company_name && r.company_name !== 'GENERAL' && (
                            <div style={{ fontSize: 11, color: '#0369a1' }}>{r.company_name}</div>
                          )}
                        </td>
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
                          No patient reports match this view. Click &quot;+ New Pat&apos;s Details&quot; to create one.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'mis' && (
          <MISReportsView
            initialSubTab={misSubTab}
            doctors={doctors}
            companies={companies}
            staffUsers={staffUsers}
            onOpenReport={(id) => openReportEditor(id)}
            onOpenPrint={(id) => openPrintPreview(id)}
            onRefreshCore={loadCore}
          />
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

        {tab === 'master' && (
          <TestMasterView
            panels={panels}
            companies={companies}
            microbiology={microbiology}
            initialSubTab={masterSubTab}
            onRefresh={loadCore}
          />
        )}

        {tab === 'machines' && <MachineView panels={panels} onRefreshDashboard={loadCore} />}

        {tab === 'settings' && (
          <SettingsView
            user={user}
            dbMode={dbMode}
            settings={settings}
            initialSubTab={settingsSubTab}
            onSaved={(s) => {
              setSettings(s);
              loadCore();
            }}
            onRestored={loadCore}
            onOpenReportPrint={(id) => openPrintPreview(id)}
            onOpenReceipt={(id) => openReceiptPreview(id)}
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
          companies={companies}
          microbiology={microbiology}
          initialPanelType={editorInitialType}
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
