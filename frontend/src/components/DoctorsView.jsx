import React, { useEffect, useState } from 'react';
import { api } from '../api';

export default function DoctorsView({ onOpenReport, onRefreshDoctors }) {
  const [doctors, setDoctors] = useState([]);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingDoc, setEditingDoc] = useState({
    id: null,
    name: '',
    qualification: '',
    phone: '',
    hospital: '',
    commission_percent: 20,
    commission_type: 'PERCENT',
  });

  const [ledger, setLedger] = useState(null);
  const [payoutForm, setPayoutForm] = useState({
    amount: '',
    payment_date: new Date().toISOString().slice(0, 10),
    payment_mode: 'CASH',
    notes: '',
  });
  const [msg, setMsg] = useState('');

  const loadDoctors = async () => {
    const list = await api.listDoctors(fromDate, toDate);
    setDoctors(list);
  };

  useEffect(() => {
    loadDoctors();
  }, [fromDate, toDate]);

  const openLedger = async (docId) => {
    const data = await api.getDoctorLedger(docId, fromDate, toDate);
    setLedger(data);
    setPayoutForm((p) => ({
      ...p,
      amount: data.summary.balance_payable > 0 ? String(data.summary.balance_payable) : '',
    }));
  };

  const handleSaveDoctor = async (e) => {
    e.preventDefault();
    try {
      if (editingDoc.id) {
        await api.updateDoctor(editingDoc.id, editingDoc);
        setMsg(`Updated Dr. ${editingDoc.name}`);
      } else {
        await api.createDoctor(editingDoc);
        setMsg(`Added Dr. ${editingDoc.name}`);
      }
      setShowForm(false);
      setEditingDoc({
        id: null,
        name: '',
        qualification: '',
        phone: '',
        hospital: '',
        commission_percent: 20,
        commission_type: 'PERCENT',
      });
      await loadDoctors();
      onRefreshDoctors?.();
      setTimeout(() => setMsg(''), 3000);
    } catch (err) {
      alert(err.message);
    }
  };

  const handleRecordPayout = async (e) => {
    e.preventDefault();
    if (!ledger) return;
    try {
      await api.recordDoctorPayout(ledger.doctor.id, {
        ...payoutForm,
        amount: Number(payoutForm.amount),
      });
      await openLedger(ledger.doctor.id);
      await loadDoctors();
      setMsg('Doctor payout recorded!');
      setTimeout(() => setMsg(''), 3000);
    } catch (err) {
      alert(err.message);
    }
  };

  const setPresetRange = (type) => {
    const now = new Date();
    const isoToday = now.toISOString().slice(0, 10);
    if (type === 'today') {
      setFromDate(isoToday);
      setToDate(isoToday);
    } else if (type === 'month') {
      const start = `${isoToday.slice(0, 8)}01`;
      setFromDate(start);
      setToDate(isoToday);
    } else {
      setFromDate('');
      setToDate('');
    }
  };

  const grandTotals = doctors.reduce(
    (acc, d) => ({
      patients: acc.patients + Number(d.total_patients || 0),
      net: acc.net + Number(d.total_net || 0),
      comm: acc.comm + Number(d.total_commission || 0),
      paid: acc.paid + Number(d.total_payouts || 0),
      bal: acc.bal + Number(d.balance_payable || 0),
    }),
    { patients: 0, net: 0, comm: 0, paid: 0, bal: 0 }
  );

  return (
    <div>
      <div className="topbar no-print">
        <div>
          <h2>Doctors Master &amp; Commission Ledger</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Har Doctor ke refer kiye hue patients ki list, bill amount, aur commission calculation
          </span>
        </div>
        <div className="topbar-actions">
          {ledger && (
            <button className="btn secondary" onClick={() => setLedger(null)}>
              ← Back to All Doctors
            </button>
          )}
          <button
            className="btn"
            onClick={() => {
              setEditingDoc({
                id: null,
                name: '',
                qualification: '',
                phone: '',
                hospital: '',
                commission_percent: 20,
                commission_type: 'PERCENT',
              });
              setShowForm(!showForm);
            }}
          >
            {showForm ? 'Close Form' : '+ Add Referring Doctor'}
          </button>
        </div>
      </div>

      {msg && (
        <div className="card no-print" style={{ background: '#dcfce7', color: '#166534', padding: 10 }}>
          {msg}
        </div>
      )}

      <div className="card no-print" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div>
          <label>From Date</label>
          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
        </div>
        <div>
          <label>To Date</label>
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
        </div>
        <button className="btn secondary sm" onClick={() => setPresetRange('today')}>Today</button>
        <button className="btn secondary sm" onClick={() => setPresetRange('month')}>This Month</button>
        <button className="btn secondary sm" onClick={() => setPresetRange('all')}>All Time</button>
      </div>

      {showForm && (
        <form className="card no-print" onSubmit={handleSaveDoctor}>
          <h4 style={{ marginTop: 0 }}>{editingDoc.id ? `Edit Dr. ${editingDoc.name}` : 'Add Referring Doctor'}</h4>
          <div className="form-grid">
            <div>
              <label>Doctor Name *</label>
              <input
                required
                value={editingDoc.name}
                onChange={(e) => setEditingDoc({ ...editingDoc, name: e.target.value })}
                placeholder="e.g. RAMESH G"
              />
            </div>
            <div>
              <label>Qualification</label>
              <input
                value={editingDoc.qualification}
                onChange={(e) => setEditingDoc({ ...editingDoc, qualification: e.target.value })}
                placeholder="M.B.B.S., M.D."
              />
            </div>
            <div>
              <label>Mobile / Phone</label>
              <input
                value={editingDoc.phone}
                onChange={(e) => setEditingDoc({ ...editingDoc, phone: e.target.value })}
                placeholder="9876543210"
              />
            </div>
            <div>
              <label>Clinic / Hospital</label>
              <input
                value={editingDoc.hospital}
                onChange={(e) => setEditingDoc({ ...editingDoc, hospital: e.target.value })}
                placeholder="City Hospital"
              />
            </div>
            <div>
              <label>Commission Type</label>
              <select
                value={editingDoc.commission_type}
                onChange={(e) => setEditingDoc({ ...editingDoc, commission_type: e.target.value })}
              >
                <option value="PERCENT">Percentage (% of Net Bill)</option>
                <option value="FIXED">Fixed Amount (₹ per Patient)</option>
              </select>
            </div>
            <div>
              <label>{editingDoc.commission_type === 'FIXED' ? 'Fixed Amount (₹)' : 'Commission (%)'}</label>
              <input
                type="number"
                step="0.5"
                min="0"
                value={editingDoc.commission_percent}
                onChange={(e) => setEditingDoc({ ...editingDoc, commission_percent: Number(e.target.value) })}
              />
            </div>
          </div>
          <div style={{ marginTop: 12 }}>
            <button className="btn success" type="submit">
              Save Doctor
            </button>
          </div>
        </form>
      )}

      {!ledger ? (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-label">Total Referred Patients</div>
              <div className="stat-value">{grandTotals.patients}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Total Business (Net)</div>
              <div className="stat-value">₹{grandTotals.net.toFixed(2)}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Total Commission Earned</div>
              <div className="stat-value" style={{ color: '#d97706' }}>₹{grandTotals.comm.toFixed(2)}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Balance Commission Payable</div>
              <div className="stat-value" style={{ color: '#dc2626' }}>₹{grandTotals.bal.toFixed(2)}</div>
            </div>
          </div>

          <div className="card">
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Doctor Name</th>
                    <th>Hospital / Phone</th>
                    <th>Comm. Rate</th>
                    <th>Patients</th>
                    <th>Total Net Bill</th>
                    <th>Total Commission</th>
                    <th>Paid Out</th>
                    <th>Balance Payable</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {doctors.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <strong>{d.name}</strong>
                        {d.qualification && <div style={{ fontSize: 11, color: '#64748b' }}>{d.qualification}</div>}
                      </td>
                      <td>
                        <div>{d.hospital || '-'}</div>
                        <div style={{ fontSize: 11, color: '#64748b' }}>{d.phone}</div>
                      </td>
                      <td>
                        <span className="badge blue">
                          {d.commission_type === 'FIXED' ? `₹${d.commission_percent}/pt` : `${d.commission_percent}%`}
                        </span>
                      </td>
                      <td><strong>{d.total_patients}</strong></td>
                      <td>₹{Number(d.total_net || 0).toFixed(2)}</td>
                      <td><strong style={{ color: '#b45309' }}>₹{Number(d.total_commission || 0).toFixed(2)}</strong></td>
                      <td>₹{Number(d.total_payouts || 0).toFixed(2)}</td>
                      <td>
                        <strong style={{ color: d.balance_payable > 0 ? '#dc2626' : '#16a34a' }}>
                          ₹{Number(d.balance_payable || 0).toFixed(2)}
                        </strong>
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          <button className="btn sm" onClick={() => openLedger(d.id)}>
                            Patients &amp; Statement
                          </button>
                          <button
                            className="btn secondary sm"
                            onClick={() => {
                              setEditingDoc(d);
                              setShowForm(true);
                            }}
                          >
                            Edit
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        <div>
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
              <div>
                <h3 style={{ margin: 0 }}>Doctor Commission Statement — Dr. {ledger.doctor.name}</h3>
                <span style={{ fontSize: 12, color: '#64748b' }}>
                  {[ledger.doctor.qualification, ledger.doctor.hospital, ledger.doctor.phone].filter(Boolean).join(' • ') || 'Referring Doctor'}
                  {' • '}Rate: {ledger.doctor.commission_type === 'FIXED' ? `₹${ledger.doctor.commission_percent}/patient` : `${ledger.doctor.commission_percent}%`}
                </span>
              </div>
              <button className="btn success no-print" onClick={() => window.print()}>
                Print Statement
              </button>
            </div>

            <div className="stats-grid" style={{ marginTop: 14 }}>
              <div className="stat-card">
                <div className="stat-label">Total Patients</div>
                <div className="stat-value">{ledger.summary.total_patients}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Net Bill Total</div>
                <div className="stat-value">₹{ledger.summary.total_net.toFixed(2)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Total Commission</div>
                <div className="stat-value" style={{ color: '#d97706' }}>₹{ledger.summary.total_commission.toFixed(2)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Balance Payable</div>
                <div className="stat-value" style={{ color: '#dc2626' }}>₹{ledger.summary.balance_payable.toFixed(2)}</div>
              </div>
            </div>

            <h4>Doctor-Wise Patient List</h4>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Lab No.</th>
                    <th>Patient Name</th>
                    <th>Tests</th>
                    <th>Gross (₹)</th>
                    <th>Discount</th>
                    <th>Net Bill (₹)</th>
                    <th>Comm %</th>
                    <th>Commission (₹)</th>
                    <th className="no-print">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {ledger.reports.map((r) => (
                    <tr key={r.id}>
                      <td>{r.collection_date}</td>
                      <td><strong>{r.lab_no}</strong></td>
                      <td>{r.patient_name}</td>
                      <td style={{ fontSize: 12 }}>{(r.tests || []).join(', ')}</td>
                      <td>₹{Number(r.gross_amount || 0).toFixed(2)}</td>
                      <td>₹{Number(r.discount_amount || 0).toFixed(2)}</td>
                      <td><strong>₹{Number(r.net_amount || 0).toFixed(2)}</strong></td>
                      <td>{r.commission_percent}%</td>
                      <td><strong>₹{Number(r.commission_amount || 0).toFixed(2)}</strong></td>
                      <td className="no-print">
                        <button className="btn secondary sm" onClick={() => onOpenReport?.(r.id)}>
                          Open
                        </button>
                      </td>
                    </tr>
                  ))}
                  {ledger.reports.length === 0 && (
                    <tr>
                      <td colSpan={10} style={{ color: '#64748b' }}>
                        No patients found for this doctor in the selected date range.
                      </td>
                    </tr>
                  )}
                </tbody>
                {ledger.reports.length > 0 && (
                  <tfoot>
                    <tr style={{ background: '#f8fafc', fontWeight: 700 }}>
                      <td colSpan={4}>GRAND TOTAL ({ledger.summary.total_patients} Patients)</td>
                      <td>₹{ledger.summary.total_gross.toFixed(2)}</td>
                      <td>₹{ledger.summary.total_discount.toFixed(2)}</td>
                      <td>₹{ledger.summary.total_net.toFixed(2)}</td>
                      <td>-</td>
                      <td>₹{ledger.summary.total_commission.toFixed(2)}</td>
                      <td className="no-print"></td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </div>

          <div className="card no-print">
            <h4 style={{ marginTop: 0 }}>Record Commission Payout to Dr. {ledger.doctor.name}</h4>
            <form onSubmit={handleRecordPayout} className="form-grid">
              <div>
                <label>Payout Amount (₹) *</label>
                <input
                  required
                  type="number"
                  step="0.01"
                  min="1"
                  value={payoutForm.amount}
                  onChange={(e) => setPayoutForm({ ...payoutForm, amount: e.target.value })}
                />
              </div>
              <div>
                <label>Payment Date</label>
                <input
                  type="date"
                  value={payoutForm.payment_date}
                  onChange={(e) => setPayoutForm({ ...payoutForm, payment_date: e.target.value })}
                />
              </div>
              <div>
                <label>Mode</label>
                <select
                  value={payoutForm.payment_mode}
                  onChange={(e) => setPayoutForm({ ...payoutForm, payment_mode: e.target.value })}
                >
                  <option value="CASH">CASH</option>
                  <option value="UPI">UPI</option>
                  <option value="BANK">BANK TRANSFER</option>
                </select>
              </div>
              <div>
                <label>Notes</label>
                <input
                  value={payoutForm.notes}
                  onChange={(e) => setPayoutForm({ ...payoutForm, notes: e.target.value })}
                  placeholder="Monthly settlement"
                />
              </div>
              <div style={{ display: 'flex', alignItems: 'flex-end' }}>
                <button className="btn success" type="submit">
                  Save Payout
                </button>
              </div>
            </form>

            {ledger.payouts.length > 0 && (
              <div className="table-scroll" style={{ marginTop: 14 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Amount</th>
                      <th>Mode</th>
                      <th>Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ledger.payouts.map((p) => (
                      <tr key={p.id}>
                        <td>{p.payment_date}</td>
                        <td><strong>₹{Number(p.amount).toFixed(2)}</strong></td>
                        <td><span className="badge green">{p.payment_mode}</span></td>
                        <td>{p.notes || '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
