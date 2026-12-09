import React, { useEffect, useState } from 'react';
import { api } from '../api';

const MIS_TABS = [
  { key: 'date_collection', label: 'Date Wise Collection' },
  { key: 'dr_collection', label: 'Date Wise Dr. Collection' },
  { key: 'test_collection', label: 'Test Wise Collection' },
  { key: 'due_receive', label: 'Patient Due Receive (F11)' },
  { key: 'user_collection', label: 'Userwise Collection (F12)' },
  { key: 'patient_search', label: 'Date Wise Patient Search' },
  { key: 'company_search', label: 'Date Wise Company Search' },
  { key: 'report_status', label: 'Patient Report Status' },
  { key: 'culture_reports', label: 'Culture Reports' },
];

export default function MISReportsView({
  initialSubTab = 'date_collection',
  doctors = [],
  companies = [],
  staffUsers = [],
  onOpenReport,
  onOpenPrint,
  onRefreshCore,
}) {
  const [subTab, setSubTab] = useState(initialSubTab);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [doctorId, setDoctorId] = useState('');
  const [companyId, setCompanyId] = useState('');
  const [username, setUsername] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [data, setData] = useState({ summary: {}, grouped_rows: [], rows: [] });
  const [loading, setLoading] = useState(false);

  const [dueModalRep, setDueModalRep] = useState(null);
  const [dueAmount, setDueAmount] = useState('');
  const [dueMode, setDueMode] = useState('CASH');

  useEffect(() => {
    setSubTab(initialSubTab);
  }, [initialSubTab]);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getMisReport(subTab, {
        from_date: fromDate,
        to_date: toDate,
        doctor_id: doctorId,
        company_id: companyId,
        username,
        status: statusFilter,
        search,
      });
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [subTab, fromDate, toDate, doctorId, companyId, username, statusFilter, search]);

  const handleCollectDue = async (e) => {
    e.preventDefault();
    if (!dueModalRep) return;
    await api.collectDue(dueModalRep.id, Number(dueAmount || 0), dueMode);
    setDueModalRep(null);
    await load();
    await onRefreshCore?.();
  };

  const s = data.summary || {};

  return (
    <div>
      <div className="topbar no-print">
        <div>
          <h2>MIS Reports &amp; Daily Register</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Date-wise collection, Doctor/Test/User/Company reports, Pending Dues (F11), Report Status &amp; Culture log
          </span>
        </div>
        <button className="btn secondary" onClick={() => window.print()}>
          Print MIS Statement
        </button>
      </div>

      <div className="card no-print" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', padding: 10 }}>
        {MIS_TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            className={`btn sm ${subTab === t.key ? '' : 'secondary'}`}
            onClick={() => setSubTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="card no-print" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'end' }}>
        <div>
          <label>From Date</label>
          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
        </div>
        <div>
          <label>To Date</label>
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
        </div>
        {['dr_collection', 'patient_search', 'date_collection'].includes(subTab) && (
          <div>
            <label>Doctor</label>
            <select value={doctorId} onChange={(e) => setDoctorId(e.target.value)}>
              <option value="">All Doctors</option>
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </div>
        )}
        {['company_search', 'patient_search'].includes(subTab) && (
          <div>
            <label>Company / Rate Card</label>
            <select value={companyId} onChange={(e) => setCompanyId(e.target.value)}>
              <option value="">All Companies</option>
              {companies.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
        )}
        {subTab === 'user_collection' && (
          <div>
            <label>User / Staff</label>
            <select value={username} onChange={(e) => setUsername(e.target.value)}>
              <option value="">All Users</option>
              {staffUsers.map((u) => (
                <option key={u.id} value={u.username}>@{u.username} ({u.full_name})</option>
              ))}
            </select>
          </div>
        )}
        {subTab === 'report_status' && (
          <div>
            <label>Report Status</label>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="PENDING">PENDING</option>
              <option value="IN_PROGRESS">IN_PROGRESS</option>
              <option value="VERIFIED">VERIFIED</option>
              <option value="PRINTED">PRINTED</option>
            </select>
          </div>
        )}
        <div style={{ flex: '1 1 200px' }}>
          <label>Search Patient / Lab No / Phone</label>
          <input
            placeholder="Type to filter..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <button
          type="button"
          className="btn secondary sm"
          onClick={() => {
            setFromDate('');
            setToDate('');
            setDoctorId('');
            setCompanyId('');
            setUsername('');
            setStatusFilter('');
            setSearch('');
          }}
        >
          Reset
        </button>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Total Patients</div>
          <div className="stat-value">{s.count || 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Net Billed</div>
          <div className="stat-value">₹{Number(s.total_net || 0).toFixed(0)}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Collected Amount</div>
          <div className="stat-value" style={{ color: '#16a34a' }}>₹{Number(s.total_paid || 0).toFixed(0)}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Pending Due</div>
          <div className="stat-value" style={{ color: '#dc2626' }}>₹{Number(s.total_due || 0).toFixed(0)}</div>
        </div>
      </div>

      {/* Grouped summary tables for Dr / Test / User / Company views */}
      {subTab === 'dr_collection' && (
        <div className="card">
          <h4 style={{ marginTop: 0 }}>Doctor Wise Collection Summary</h4>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Doctor Name</th>
                  <th>Patients</th>
                  <th>Gross (₹)</th>
                  <th>Discount (₹)</th>
                  <th>Net (₹)</th>
                  <th>Paid (₹)</th>
                  <th>Due (₹)</th>
                  <th>Commission (₹)</th>
                </tr>
              </thead>
              <tbody>
                {(data.grouped_rows || []).map((g, i) => (
                  <tr key={i}>
                    <td><strong>{g.ref_doctor}</strong></td>
                    <td>{g.patient_count}</td>
                    <td>₹{g.gross_amount.toFixed(0)}</td>
                    <td>₹{g.discount_amount.toFixed(0)}</td>
                    <td><strong>₹{g.net_amount.toFixed(0)}</strong></td>
                    <td style={{ color: '#16a34a' }}>₹{g.paid_amount.toFixed(0)}</td>
                    <td style={{ color: g.due_amount > 0 ? '#dc2626' : '#64748b' }}>₹{g.due_amount.toFixed(0)}</td>
                    <td style={{ color: '#d97706', fontWeight: 700 }}>₹{g.commission_amount.toFixed(0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === 'test_collection' && (
        <div className="card">
          <h4 style={{ marginTop: 0 }}>Test Wise Collection &amp; Count</h4>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Test / Profile Name</th>
                  <th>Total Count</th>
                  <th>Total Amount (₹)</th>
                </tr>
              </thead>
              <tbody>
                {(data.grouped_rows || []).map((g, i) => (
                  <tr key={i}>
                    <td><strong>{g.test_name}</strong></td>
                    <td><span className="badge blue">{g.test_count}</span></td>
                    <td><strong>₹{Number(g.total_amount || 0).toFixed(0)}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === 'user_collection' && (
        <div className="card">
          <h4 style={{ marginTop: 0 }}>Userwise Collection Summary (F12)</h4>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Operator Username</th>
                  <th>Bills Count</th>
                  <th>Gross (₹)</th>
                  <th>Discount (₹)</th>
                  <th>Net Billed (₹)</th>
                  <th>Collected (₹)</th>
                  <th>Due (₹)</th>
                </tr>
              </thead>
              <tbody>
                {(data.grouped_rows || []).map((g, i) => (
                  <tr key={i}>
                    <td><strong>@{g.username}</strong></td>
                    <td>{g.patient_count}</td>
                    <td>₹{g.gross_amount.toFixed(0)}</td>
                    <td>₹{g.discount_amount.toFixed(0)}</td>
                    <td>₹{g.net_amount.toFixed(0)}</td>
                    <td style={{ color: '#16a34a', fontWeight: 700 }}>₹{g.paid_amount.toFixed(0)}</td>
                    <td style={{ color: g.due_amount > 0 ? '#dc2626' : '#64748b' }}>₹{g.due_amount.toFixed(0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === 'company_search' && (
        <div className="card">
          <h4 style={{ marginTop: 0 }}>Company / Panel Wise Summary</h4>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Company / Rate Card</th>
                  <th>Patients</th>
                  <th>Net Billed (₹)</th>
                  <th>Collected (₹)</th>
                  <th>Due (₹)</th>
                </tr>
              </thead>
              <tbody>
                {(data.grouped_rows || []).map((g, i) => (
                  <tr key={i}>
                    <td><strong>{g.company_name}</strong></td>
                    <td>{g.patient_count}</td>
                    <td>₹{g.net_amount.toFixed(0)}</td>
                    <td style={{ color: '#16a34a' }}>₹{g.paid_amount.toFixed(0)}</td>
                    <td style={{ color: g.due_amount > 0 ? '#dc2626' : '#64748b' }}>₹{g.due_amount.toFixed(0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card">
        <h4 style={{ marginTop: 0 }}>
          {MIS_TABS.find((t) => t.key === subTab)?.label} — Patient Register ({(data.rows || []).length})
          {loading ? ' (Loading...)' : ''}
        </h4>
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Lab No</th>
                <th>Date</th>
                <th>Patient Name</th>
                <th>Ref. Doctor</th>
                <th>Company</th>
                <th>Tests / Organism</th>
                <th>Net</th>
                <th>Paid / Mode</th>
                <th>Due</th>
                <th>Status</th>
                <th className="no-print">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(data.rows || []).map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.lab_no}</strong></td>
                  <td>{r.collection_date}</td>
                  <td>
                    <strong>{r.patient_name}</strong>
                    {r.created_by_username && (
                      <div style={{ fontSize: 11, color: '#64748b' }}>by @{r.created_by_username}</div>
                    )}
                  </td>
                  <td>{r.ref_doctor}</td>
                  <td>{r.company_name || 'GENERAL'}</td>
                  <td style={{ maxWidth: 260 }}>
                    {(r.panel_names || []).slice(0, 3).map((pn, i) => (
                      <span key={i} className="badge blue" style={{ marginRight: 3, marginBottom: 2 }}>{pn}</span>
                    ))}
                    {(r.panel_names || []).length > 3 && (
                      <span className="badge">+{r.panel_names.length - 3} more</span>
                    )}
                    {(r.culture_organisms || []).map((org, idx) => (
                      <div key={idx} style={{ fontSize: 11, color: '#7c2d12', fontWeight: 600 }}>
                        Organism: {org}
                      </div>
                    ))}
                  </td>
                  <td><strong>₹{Number(r.net_amount || 0).toFixed(0)}</strong></td>
                  <td>
                    ₹{Number(r.paid_amount || 0).toFixed(0)}{' '}
                    <span className="badge">{r.payment_mode}</span>
                  </td>
                  <td>
                    {Number(r.due_amount || 0) > 0 ? (
                      <strong style={{ color: '#dc2626' }}>₹{Number(r.due_amount).toFixed(0)}</strong>
                    ) : (
                      <span style={{ color: '#16a34a' }}>Clear</span>
                    )}
                  </td>
                  <td>
                    <span className={`badge ${r.status === 'VERIFIED' || r.status === 'PRINTED' ? 'green' : 'amber'}`}>
                      {r.status}
                    </span>
                  </td>
                  <td className="no-print">
                    <div style={{ display: 'flex', gap: 4 }}>
                      {Number(r.due_amount || 0) > 0 && (
                        <button
                          className="btn success sm"
                          onClick={() => {
                            setDueModalRep(r);
                            setDueAmount(String(r.due_amount));
                            setDueMode('CASH');
                          }}
                        >
                          Receive Due
                        </button>
                      )}
                      <button className="btn secondary sm" onClick={() => onOpenReport?.(r.id)}>
                        Open
                      </button>
                      <button className="btn secondary sm" onClick={() => onOpenPrint?.(r.id)}>
                        Print
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {(data.rows || []).length === 0 && (
                <tr>
                  <td colSpan={11} style={{ textAlign: 'center', color: '#64748b', padding: 24 }}>
                    No records match your selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {dueModalRep && (
        <div className="modal-backdrop">
          <div className="modal-box" style={{ maxWidth: 420 }}>
            <div className="modal-header">
              <strong>Collect Pending Due — Lab No. {dueModalRep.lab_no}</strong>
              <button className="btn secondary sm" onClick={() => setDueModalRep(null)}>Close</button>
            </div>
            <form className="modal-body" onSubmit={handleCollectDue}>
              <p style={{ marginTop: 0, fontSize: 13 }}>
                Patient: <strong>{dueModalRep.patient_name}</strong> • Pending Due:{' '}
                <strong style={{ color: '#dc2626' }}>₹{dueModalRep.due_amount}</strong>
              </p>
              <div style={{ marginBottom: 10 }}>
                <label>Amount Received (₹)</label>
                <input
                  type="number"
                  min="1"
                  max={dueModalRep.due_amount}
                  step="1"
                  required
                  value={dueAmount}
                  onChange={(e) => setDueAmount(e.target.value)}
                />
              </div>
              <div style={{ marginBottom: 14 }}>
                <label>Payment Mode</label>
                <select value={dueMode} onChange={(e) => setDueMode(e.target.value)}>
                  <option value="CASH">CASH</option>
                  <option value="UPI">UPI</option>
                  <option value="CARD">CARD</option>
                </select>
              </div>
              <button className="btn success" type="submit" style={{ width: '100%' }}>
                Confirm Due Receipt
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
