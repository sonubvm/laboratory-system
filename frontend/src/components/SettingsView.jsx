import React, { useEffect, useState } from 'react';
import { api } from '../api';

export default function SettingsView({ user, dbMode, settings, onSaved, onRestored }) {
  const [form, setForm] = useState(settings || {});
  const [savedMsg, setSavedMsg] = useState('');
  const [errMsg, setErrMsg] = useState('');

  useEffect(() => {
    if (settings) setForm(settings);
  }, [settings]);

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
        letterhead_top_mm: Number(form.letterhead_top_mm || 30),
        next_lab_no: Number(form.next_lab_no || 1),
      });
      onSaved(updated);
      setSavedMsg('Your personal lab settings have been saved permanently!');
      setTimeout(() => setSavedMsg(''), 3500);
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
      setSavedMsg(`Backup restored! Doctors: ${res.restored_doctors}, Reports: ${res.restored_reports}`);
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
          <h2>Lab Settings, Print Layout &amp; Data Backup</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Logged in as <strong>{user?.username}</strong> ({user?.full_name}) • Database: <strong>{dbMode}</strong>
          </span>
        </div>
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

      <form className="card" onSubmit={handleSave}>
        <h4 style={{ marginTop: 0 }}>Your Private Lab Profile &amp; Print Configuration</h4>
        <div className="form-grid">
          <div>
            <label>Laboratory Name</label>
            <input
              value={form.lab_name || ''}
              onChange={(e) => setForm({ ...form, lab_name: e.target.value })}
            />
          </div>
          <div>
            <label>Tagline</label>
            <input
              value={form.tagline || ''}
              onChange={(e) => setForm({ ...form, tagline: e.target.value })}
            />
          </div>
          <div>
            <label>Address</label>
            <input
              value={form.address || ''}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
            />
          </div>
          <div>
            <label>Phone</label>
            <input
              value={form.phone || ''}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
          </div>
          <div>
            <label>Technician Name</label>
            <input
              value={form.technician_name || ''}
              onChange={(e) => setForm({ ...form, technician_name: e.target.value })}
            />
          </div>
          <div>
            <label>Pathologist Name</label>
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
            <label>Next Auto Lab No.</label>
            <input
              type="number"
              value={form.next_lab_no || 1}
              onChange={(e) => setForm({ ...form, next_lab_no: e.target.value })}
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
            Print Lab Name &amp; Address Header (For Plain A4 Paper)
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
        </div>

        <div style={{ marginTop: 16 }}>
          <button className="btn success" type="submit">
            Save My Lab Settings
          </button>
        </div>
      </form>

      <div className="card">
        <h4 style={{ marginTop: 0 }}>Full Lab Backup &amp; Restore (Settings, Doctors &amp; Patient Records)</h4>
        <p style={{ fontSize: 13, color: '#475569', marginTop: 0 }}>
          Apne lab ke saare settings, doctors, commissions, aur patient reports ek click me JSON file me backup lein ya restore karein.
          Cloud hosting par permanent auto-save ke liye Render Environment me <code>DATABASE_URL</code> (PostgreSQL) set karein.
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
  );
}
