import React, { useEffect, useState } from 'react';
import { api } from '../api';

export default function BillingView({ onOpenReceipt }) {
  const [data, setData] = useState(null);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [paymentMode, setPaymentMode] = useState('');

  const load = async () => {
    const res = await api.getBillingLedger(fromDate, toDate, paymentMode);
    setData(res);
  };

  useEffect(() => {
    load();
  }, [fromDate, toDate, paymentMode]);

  const setPreset = (type) => {
    const today = new Date().toISOString().slice(0, 10);
    if (type === 'today') {
      setFromDate(today);
      setToDate(today);
    } else if (type === 'month') {
      setFromDate(`${today.slice(0, 8)}01`);
      setToDate(today);
    } else {
      setFromDate('');
      setToDate('');
    }
  };

  const handleCollectDue = async (rep) => {
    const mode = window.prompt('Payment Mode (CASH / UPI / CARD):', 'CASH');
    if (!mode) return;
    await api.collectDue(rep.id, rep.due_amount, mode.toUpperCase());
    await load();
  };

  const sum = data?.summary || {};
  const modes = sum.by_payment_mode || {};

  return (
    <div>
      <div className="topbar no-print">
        <div>
          <h2>Daily Collection &amp; Billing Register</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Cash / UPI / Card reconciliation, pending patient dues, aur net lab income
          </span>
        </div>
        <button className="btn success" onClick={() => window.print()}>
          Print Collection Register
        </button>
      </div>

      <div className="card no-print" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div>
          <label>From Date</label>
          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
        </div>
        <div>
          <label>To Date</label>
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
        </div>
        <div>
          <label>Payment Mode</label>
          <select value={paymentMode} onChange={(e) => setPaymentMode(e.target.value)}>
            <option value="">All Modes</option>
            <option value="CASH">CASH</option>
            <option value="UPI">UPI</option>
            <option value="CARD">CARD</option>
            <option value="DUE">DUE</option>
          </select>
        </div>
        <button className="btn secondary sm" onClick={() => setPreset('today')}>Today</button>
        <button className="btn secondary sm" onClick={() => setPreset('month')}>This Month</button>
        <button className="btn secondary sm" onClick={() => setPreset('all')}>All Time</button>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Net Billed ({sum.count || 0} Bills)</div>
          <div className="stat-value">₹{Number(sum.total_net || 0).toFixed(2)}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Total Collected</div>
          <div className="stat-value" style={{ color: '#16a34a' }}>₹{Number(sum.total_paid || 0).toFixed(2)}</div>
          <div style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>
            Cash: ₹{Number(modes.CASH || 0).toFixed(0)} • UPI: ₹{Number(modes.UPI || 0).toFixed(0)} • Card: ₹{Number(modes.CARD || 0).toFixed(0)}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Pending Patient Dues</div>
          <div className="stat-value" style={{ color: '#dc2626' }}>₹{Number(sum.total_due || 0).toFixed(2)}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Net After Dr. Commission</div>
          <div className="stat-value" style={{ color: '#0369a1' }}>₹{Number(sum.net_after_commission || 0).toFixed(2)}</div>
          <div style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>
            Dr. Comm: ₹{Number(sum.total_commission || 0).toFixed(2)}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Lab No.</th>
                <th>Patient</th>
                <th>Ref. Doctor</th>
                <th>Gross</th>
                <th>Discount</th>
                <th>Net</th>
                <th>Paid</th>
                <th>Due</th>
                <th>Mode</th>
                <th className="no-print">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(data?.reports || []).map((r) => (
                <tr key={r.id}>
                  <td>{r.collection_date}</td>
                  <td><strong>{r.lab_no}</strong></td>
                  <td>{r.patient_name}</td>
                  <td>{r.ref_doctor}</td>
                  <td>₹{Number(r.gross_amount || 0).toFixed(2)}</td>
                  <td>₹{Number(r.discount_amount || 0).toFixed(2)}</td>
                  <td><strong>₹{Number(r.net_amount || 0).toFixed(2)}</strong></td>
                  <td style={{ color: '#16a34a' }}>₹{Number(r.paid_amount || 0).toFixed(2)}</td>
                  <td style={{ color: r.due_amount > 0 ? '#dc2626' : '#64748b', fontWeight: r.due_amount > 0 ? 700 : 400 }}>
                    ₹{Number(r.due_amount || 0).toFixed(2)}
                  </td>
                  <td><span className="badge blue">{r.payment_mode}</span></td>
                  <td className="no-print">
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      <button className="btn secondary sm" onClick={() => onOpenReceipt?.(r.id)}>
                        Receipt
                      </button>
                      {r.due_amount > 0 && (
                        <button className="btn success sm" onClick={() => handleCollectDue(r)}>
                          Collect Due
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {(data?.reports || []).length === 0 && (
                <tr>
                  <td colSpan={11} style={{ color: '#64748b' }}>
                    No billing records found for the selected filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
