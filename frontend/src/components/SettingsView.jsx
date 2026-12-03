import React, { useEffect, useState } from 'react';
import { api } from '../api';

export default function SettingsView({ settings, onSaved }) {
  const [form, setForm] = useState(settings || {});
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    if (settings) setForm(settings);
  }, [settings]);

  const handleSave = async (e) => {
    e.preventDefault();
    const updated = await api.updateSettings({
      ...form,
      use_letterhead_gap: form.use_letterhead_gap ? 1 : 0,
      show_lab_header: form.show_lab_header ? 1 : 0,
      show_barcode: form.show_barcode ? 1 : 0,
      show_signatures: form.show_signatures ? 1 : 0,
      letterhead_top_mm: Number(form.letterhead_top_mm || 30),
      next_lab_no: Number(form.next_lab_no || 19),
    });
    onSaved(updated);
    setSavedMsg('Settings saved!');
    setTimeout(() => setSavedMsg(''), 3000);
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h2>Lab Settings &amp; Print Layout</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Pre-printed letterhead pad ya plain A4 paper print layout yahan se configure karein
          </span>
        </div>
      </div>

      {savedMsg && (
        <div className="card" style={{ background: '#dcfce7', color: '#166534', padding: 10 }}>
          {savedMsg}
        </div>
      )}

      <form className="card" onSubmit={handleSave}>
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
              value={form.next_lab_no || 19}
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
        </div>

        <div style={{ display: 'flex', gap: 20, marginTop: 16, flexWrap: 'wrap' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <input
              type="checkbox"
              style={{ width: 'auto' }}
              checked={Boolean(form.use_letterhead_gap)}
              onChange={(e) => setForm({ ...form, use_letterhead_gap: e.target.checked })}
            />
            Leave Top Gap for Pre-printed Lab Pad (Matches Demo PDF)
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
            Save Print &amp; Lab Settings
          </button>
        </div>
      </form>
    </div>
  );
}
