import React, { useEffect, useState } from 'react';
import { api, getReportPdfUrl } from '../api';

export default function SettingsView({
  user,
  dbMode,
  settings,
  initialSubTab = 'profile',
  onSaved,
  onRestored,
  onOpenReportPrint,
  onOpenReceipt,
}) {
  const [subTab, setSubTab] = useState(initialSubTab);
  const [form, setForm] = useState(settings || {});
  const [savedMsg, setSavedMsg] = useState('');
  const [errMsg, setErrMsg] = useState('');

  // Staff / New User state
  const [staffUsers, setStaffUsers] = useState([]);
  const [staffForm, setStaffForm] = useState({ username: '', full_name: '', password: '', role: 'STAFF' });

  // Date-wise delete state
  const [delDates, setDelDates] = useState({ from_date: '', to_date: '' });

  // Year End state
  const [yearEnd, setYearEnd] = useState({
    financial_year: settings?.financial_year || '2026-27',
    lab_no_prefix: settings?.lab_no_prefix || '',
    reset_lab_no: true,
  });

  // Quick Print Utility
  const [quickLabNo, setQuickLabNo] = useState('');

  useEffect(() => {
    setSubTab(initialSubTab);
  }, [initialSubTab]);

  useEffect(() => {
    if (settings) {
      setForm(settings);
      setYearEnd((prev) => ({
        ...prev,
        financial_year: settings.financial_year || prev.financial_year,
        lab_no_prefix: settings.lab_no_prefix || '',
      }));
    }
  }, [settings]);

  const loadStaff = async () => {
    try {
      const list = await api.listStaffUsers();
      setStaffUsers(list);
    } catch {
      // ignore if restricted
    }
  };

  useEffect(() => {
    loadStaff();
  }, []);

  const flash = (msg) => {
    setSavedMsg(msg);
    setErrMsg('');
    setTimeout(() => setSavedMsg(''), 4000);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setErrMsg('');
    try {
      const updated = await api.updateSettings({
        ...form,
        use_letterhead_gap: form.use_letterhead_gap ? 1 : 0,
        show_lab_header: form.show_lab_header ? 1 : 0,
        show_barcode: form.show_barcode ? 1 : 0,
        show_signatures: form.show_signatures ? 1 : 0,
        auto_print_receipt: form.auto_print_receipt ? 1 : 0,
        enable_sms_whatsapp: form.enable_sms_whatsapp ? 1 : 0,
        print_font_size: Number(form.print_font_size || 12),
        letterhead_top_mm: Number(form.letterhead_top_mm || 30),
        next_lab_no: Number(form.next_lab_no || 1),
      });
      onSaved(updated);
      flash('Your personal lab settings, print options & signatures have been saved!');
    } catch (err) {
      setErrMsg(err.message);
    }
  };

  const handleCreateStaff = async (e) => {
    e.preventDefault();
    setErrMsg('');
    try {
      await api.createStaffUser(staffForm);
      setStaffForm({ username: '', full_name: '', password: '', role: 'STAFF' });
      await loadStaff();
      flash('New operator/staff login created! They share this lab workspace & appear in Userwise Collection (F12).');
    } catch (err) {
      setErrMsg(err.message);
    }
  };

  const handleDeleteByDate = async (e) => {
    e.preventDefault();
    if (!delDates.from_date || !delDates.to_date) {
      setErrMsg('Please select both From Date and To Date');
      return;
    }
    if (!window.confirm(`Permanently delete ALL patient reports between ${delDates.from_date} and ${delDates.to_date}? This cannot be undone!`)) {
      return;
    }
    try {
      const res = await api.deleteReportsByDate(delDates.from_date, delDates.to_date);
      onRestored?.();
      flash(`Deleted ${res.deleted_count} report(s) in date range ${delDates.from_date} to ${delDates.to_date}.`);
    } catch (err) {
      setErrMsg(err.message);
    }
  };

  const handleYearEnd = async (e) => {
    e.preventDefault();
    if (!window.confirm(`Apply Year End setting (${yearEnd.financial_year})${yearEnd.reset_lab_no ? ' and reset Next Lab No. to 1' : ''}?`)) {
      return;
    }
    try {
      const updated = await api.yearEndRollover(yearEnd);
      onSaved(updated);
      flash(`Year End updated to ${updated.financial_year} (Prefix: "${updated.lab_no_prefix || '-'}", Next Lab No: ${updated.next_lab_no}).`);
    } catch (err) {
      setErrMsg(err.message);
    }
  };

  const handleQuickLookup = async (mode) => {
    if (!quickLabNo.trim()) return;
    setErrMsg('');
    try {
      const all = await api.listReports(quickLabNo.trim());
      const match = all.find((r) => String(r.lab_no).toLowerCase() === quickLabNo.trim().toLowerCase()) || all[0];
      if (!match) {
        setErrMsg(`No report found matching Lab No. "${quickLabNo}"`);
        return;
      }
      if (mode === 'pdf') window.open(getReportPdfUrl(match.id, false), '_blank', 'noopener,noreferrer');
      else if (mode === 'receipt') onOpenReceipt?.(match.id);
      else onOpenReportPrint?.(match.id);
    } catch (err) {
      setErrMsg(err.message);
    }
  };

  const handleExportBackup = async () => {
    const data = await api.exportBackup();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lab_backup_${user?.username || 'lab'}_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportBackup = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const json = JSON.parse(text);
      const res = await api.importBackup(json);
      flash(`Backup restored! Doctors: ${res.restored_doctors}, Reports: ${res.restored_reports}`);
      onRestored?.();
    } catch (err) {
      setErrMsg(`Restore failed: ${err.message}`);
    }
    e.target.value = '';
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h2>Utility, Lab Profile (F5), Print Options, Users &amp; Data BackUp</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Logged in as <strong>@{user?.username}</strong> ({user?.full_name}) • Database: <strong>{dbMode}</strong>
          </span>
        </div>
      </div>

      <div className="card" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', padding: 10 }}>
        {[
          ['profile', 'Lab Name (F5), Print & Signature'],
          ['users', 'Create New User / Staff'],
          ['sms', 'SMS / WhatsApp Utility'],
          ['print_util', 'Print Utility & Backup'],
          ['maintenance', 'Year End & Date Wise Delete'],
        ].map(([k, lbl]) => (
          <button
            key={k}
            type="button"
            className={`btn sm ${subTab === k ? '' : 'secondary'}`}
            onClick={() => setSubTab(k)}
          >
            {lbl}
          </button>
        ))}
      </div>

      {savedMsg && (
        <div className="card" style={{ background: '#dcfce7', color: '#166534', padding: 10 }}>
          {savedMsg}
        </div>
      )}
      {errMsg && (
        <div className="card" style={{ background: '#fee2e2', color: '#991b1b', padding: 10 }}>
          {errMsg}
        </div>
      )}

      {subTab === 'profile' && (
        <form className="card" onSubmit={handleSave}>
          <h4 style={{ marginTop: 0 }}>Lab Profile (F5), Signatures &amp; Print Options</h4>
          <div className="form-grid">
            <div>
              <label>Laboratory Name</label>
              <input value={form.lab_name || ''} onChange={(e) => setForm({ ...form, lab_name: e.target.value })} />
            </div>
            <div>
              <label>Tagline</label>
              <input value={form.tagline || ''} onChange={(e) => setForm({ ...form, tagline: e.target.value })} />
            </div>
            <div>
              <label>Address</label>
              <input value={form.address || ''} onChange={(e) => setForm({ ...form, address: e.target.value })} />
            </div>
            <div>
              <label>Phone</label>
              <input value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
            <div>
              <label>Technician Signature Name</label>
              <input
                value={form.technician_name || ''}
                onChange={(e) => setForm({ ...form, technician_name: e.target.value })}
              />
            </div>
            <div>
              <label>Pathologist / MD Signature Name</label>
              <input
                value={form.pathologist_name || ''}
                onChange={(e) => setForm({ ...form, pathologist_name: e.target.value })}
              />
            </div>
            <div>
              <label>Pathologist Qualification</label>
              <input
                value={form.pathologist_qual || ''}
                onChange={(e) => setForm({ ...form, pathologist_qual: e.target.value })}
              />
            </div>
            <div>
              <label>Second Doctor Signature (Optional)</label>
              <input
                value={form.second_doctor_name || ''}
                onChange={(e) => setForm({ ...form, second_doctor_name: e.target.value })}
                placeholder="e.g. Dr. Microbiologist"
              />
            </div>
            <div>
              <label>Second Doctor Qualification</label>
              <input
                value={form.second_doctor_qual || ''}
                onChange={(e) => setForm({ ...form, second_doctor_qual: e.target.value })}
                placeholder="e.g. M.D. (Microbiology)"
              />
            </div>
            <div>
              <label>Next Auto Lab No.</label>
              <input
                type="number"
                value={form.next_lab_no || 1}
                onChange={(e) => setForm({ ...form, next_lab_no: e.target.value })}
              />
            </div>
            <div>
              <label>Lab No. Prefix (Optional)</label>
              <input
                value={form.lab_no_prefix || ''}
                onChange={(e) => setForm({ ...form, lab_no_prefix: e.target.value })}
                placeholder="e.g. LAB-"
              />
            </div>
            <div>
              <label>Top Letterhead Gap (mm)</label>
              <input
                type="number"
                value={form.letterhead_top_mm ?? 30}
                onChange={(e) => setForm({ ...form, letterhead_top_mm: e.target.value })}
              />
            </div>
            <div>
              <label>Print Font Size (pt)</label>
              <input
                type="number"
                min="9"
                max="16"
                value={form.print_font_size ?? 12}
                onChange={(e) => setForm({ ...form, print_font_size: e.target.value })}
              />
            </div>
            <div className="span-2">
              <label>Receipt / Bill Footer Message</label>
              <input
                value={form.receipt_footer || ''}
                onChange={(e) => setForm({ ...form, receipt_footer: e.target.value })}
              />
            </div>
          </div>

          <div style={{ display: 'flex', gap: 20, marginTop: 16, flexWrap: 'wrap' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.use_letterhead_gap)}
                onChange={(e) => setForm({ ...form, use_letterhead_gap: e.target.checked })}
              />
              Leave Top Gap for Pre-printed Lab Pad
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.show_lab_header)}
                onChange={(e) => setForm({ ...form, show_lab_header: e.target.checked })}
              />
              Print Lab Name &amp; Address Header (Plain A4)
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.show_barcode)}
                onChange={(e) => setForm({ ...form, show_barcode: e.target.checked })}
              />
              Show Bottom Barcode
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.show_signatures)}
                onChange={(e) => setForm({ ...form, show_signatures: e.target.checked })}
              />
              Show Technician &amp; Pathologist Signatures
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.auto_print_receipt)}
                onChange={(e) => setForm({ ...form, auto_print_receipt: e.target.checked })}
              />
              Auto-Prompt Receipt Print
            </label>
          </div>

          <div style={{ marginTop: 16 }}>
            <button className="btn success" type="submit">
              Save My Lab Settings
            </button>
          </div>
        </form>
      )}

      {subTab === 'users' && (
        <div>
          <form className="card" onSubmit={handleCreateStaff}>
            <h4 style={{ marginTop: 0 }}>Create New User / Operator Account (Same Lab Workspace)</h4>
            <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
              Apne lab staff / reception / technician ke liye alag login banayein. Har bill par unka username record hoga aur{' '}
              <strong>Userwise Collection (F12)</strong> me dikhega.
            </p>
            <div className="form-grid">
              <div>
                <label>Username *</label>
                <input
                  required
                  value={staffForm.username}
                  onChange={(e) => setStaffForm({ ...staffForm, username: e.target.value })}
                  placeholder="e.g. reception1"
                />
              </div>
              <div>
                <label>Full Name *</label>
                <input
                  required
                  value={staffForm.full_name}
                  onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })}
                  placeholder="e.g. Priya Verma"
                />
              </div>
              <div>
                <label>Password *</label>
                <input
                  required
                  type="password"
                  value={staffForm.password}
                  onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })}
                  placeholder="Min 4 chars"
                />
              </div>
              <div>
                <label>Role</label>
                <select value={staffForm.role} onChange={(e) => setStaffForm({ ...staffForm, role: e.target.value })}>
                  <option value="STAFF">STAFF / RECEPTION</option>
                  <option value="TECHNICIAN">LAB TECHNICIAN</option>
                  <option value="PATHOLOGIST">PATHOLOGIST</option>
                </select>
              </div>
            </div>
            <div style={{ marginTop: 12 }}>
              <button className="btn success" type="submit">Create Operator User</button>
            </div>
          </form>

          <div className="card">
            <h4 style={{ marginTop: 0 }}>Active Users in This Lab Workspace ({staffUsers.length})</h4>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Username</th>
                    <th>Full Name</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {staffUsers.map((u) => (
                    <tr key={u.id}>
                      <td><strong>@{u.username}</strong></td>
                      <td>{u.full_name}</td>
                      <td><span className="badge blue">{u.role}</span></td>
                      <td>
                        <span className={`badge ${u.is_active ? 'green' : 'red'}`}>
                          {u.is_active ? 'ACTIVE' : 'DISABLED'}
                        </span>
                      </td>
                      <td>
                        {u.owner_user_id ? (
                          <button
                            className="btn danger sm"
                            onClick={async () => {
                              await api.deleteStaffUser(u.id);
                              await loadStaff();
                            }}
                          >
                            Deactivate
                          </button>
                        ) : (
                          <span style={{ fontSize: 12, color: '#64748b' }}>Main Owner</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {subTab === 'sms' && (
        <form className="card" onSubmit={handleSave}>
          <h4 style={{ marginTop: 0 }}>SMS &amp; WhatsApp Utility Settings</h4>
          <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
            Customize automatic WhatsApp / SMS alert template sent to patients when reports are ready or bills have pending dues.
          </p>
          <div style={{ marginBottom: 12 }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={Boolean(form.enable_sms_whatsapp)}
                onChange={(e) => setForm({ ...form, enable_sms_whatsapp: e.target.checked })}
              />
              Enable WhatsApp / SMS Report Ready Notification Buttons
            </label>
          </div>
          <div style={{ marginBottom: 12 }}>
            <label>Message Template (Variables: {'{patient_name}'}, {'{lab_no}'}, {'{lab_name}'}, {'{net_amount}'}, {'{due_amount}'})</label>
            <textarea
              rows={4}
              value={form.sms_template || ''}
              onChange={(e) => setForm({ ...form, sms_template: e.target.value })}
            />
          </div>
          <button className="btn success" type="submit">Save SMS / WhatsApp Template</button>
        </form>
      )}

      {subTab === 'print_util' && (
        <div>
          <div className="card">
            <h4 style={{ marginTop: 0 }}>Print Utility (Quick Lab No. Reprint)</h4>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                style={{ maxWidth: 260 }}
                placeholder="Enter Lab No. (e.g. 1 or 25)..."
                value={quickLabNo}
                onChange={(e) => setQuickLabNo(e.target.value)}
              />
              <button type="button" className="btn" onClick={() => handleQuickLookup('report')}>
                Open Print Preview
              </button>
              <button type="button" className="btn secondary" onClick={() => handleQuickLookup('pdf')}>
                Open PDF Directly
              </button>
              <button type="button" className="btn secondary" onClick={() => handleQuickLookup('receipt')}>
                Print Bill Receipt
              </button>
            </div>
          </div>

          <div className="card">
            <h4 style={{ marginTop: 0 }}>Data BackUp &amp; Restore (Settings, Doctors, Catalog &amp; Patient Records)</h4>
            <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
              Apne lab ke saare settings, doctors, commissions, aur patient reports ek click me JSON file me backup lein ya restore karein.
            </p>
            <div className="topbar-actions">
              <button type="button" className="btn" onClick={handleExportBackup}>
                Download Full Backup (.json)
              </button>
              <label className="btn secondary" style={{ margin: 0, cursor: 'pointer' }}>
                Restore from Backup (.json)
                <input type="file" accept=".json,application/json" style={{ display: 'none' }} onChange={handleImportBackup} />
              </label>
            </div>
          </div>
        </div>
      )}

      {subTab === 'maintenance' && (
        <div>
          <form className="card" onSubmit={handleYearEnd}>
            <h4 style={{ marginTop: 0 }}>Year End Rollover (Financial Year &amp; Lab No. Series)</h4>
            <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
              Naye Financial Year shuru hone par Financial Year update aur Lab No. prefix/serial reset karein (purane records safe rahenge).
            </p>
            <div className="form-grid">
              <div>
                <label>New Financial Year</label>
                <input
                  required
                  value={yearEnd.financial_year}
                  onChange={(e) => setYearEnd({ ...yearEnd, financial_year: e.target.value })}
                  placeholder="e.g. 2027-28"
                />
              </div>
              <div>
                <label>Lab No. Prefix (e.g. 27-)</label>
                <input
                  value={yearEnd.lab_no_prefix}
                  onChange={(e) => setYearEnd({ ...yearEnd, lab_no_prefix: e.target.value })}
                  placeholder="Optional"
                />
              </div>
              <div style={{ display: 'flex', alignItems: 'center', paddingTop: 18 }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 6, margin: 0 }}>
                  <input
                    type="checkbox"
                    style={{ width: 'auto' }}
                    checked={yearEnd.reset_lab_no}
                    onChange={(e) => setYearEnd({ ...yearEnd, reset_lab_no: e.target.checked })}
                  />
                  Reset Next Lab No. to 1
                </label>
              </div>
            </div>
            <div style={{ marginTop: 12 }}>
              <button className="btn success" type="submit">Apply Year End Rollover</button>
            </div>
          </form>

          <form className="card" style={{ borderColor: '#fecaca', background: '#fffbfb' }} onSubmit={handleDeleteByDate}>
            <h4 style={{ marginTop: 0, color: '#991b1b' }}>Date Wise Delete Records (Cleanup Utility)</h4>
            <p style={{ fontSize: 13, color: '#7f1d1d', marginTop: 0 }}>
              Warning: Selected date range ke saare patient reports aur unke lab results permanently delete ho jayenge. Pehle Backup (.json) download karna recommended hai!
            </p>
            <div className="form-grid">
              <div>
                <label>From Date *</label>
                <input
                  type="date"
                  required
                  value={delDates.from_date}
                  onChange={(e) => setDelDates({ ...delDates, from_date: e.target.value })}
                />
              </div>
              <div>
                <label>To Date *</label>
                <input
                  type="date"
                  required
                  value={delDates.to_date}
                  onChange={(e) => setDelDates({ ...delDates, to_date: e.target.value })}
                />
              </div>
            </div>
            <div style={{ marginTop: 12 }}>
              <button className="btn danger" type="submit">Delete Records in Selected Date Range</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
