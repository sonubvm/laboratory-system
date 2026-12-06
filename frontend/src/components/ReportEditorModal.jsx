import React, { useEffect, useState } from 'react';
import { api } from '../api';

export default function ReportEditorModal({ report, allPanels, doctors, onClose, onSaved, onOpenPrint }) {
  const isNew = !report;
  const [form, setForm] = useState({
    lab_no: '',
    patient_name: '',
    age_value: '',
    age_unit: 'YEAR',
    sex: 'M',
    phone: '',
    ref_doctor: 'RAMESH G',
    collection_date: '',
    reported_date: '',
    status: 'PENDING',
    notes: '',
  });
  const [selectedPanelIds, setSelectedPanelIds] = useState([]);
  const [panelStates, setPanelStates] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (report) {
      setForm({
        lab_no: report.lab_no || '',
        patient_name: report.patient_name || '',
        age_value: report.age_value ?? '',
        age_unit: report.age_unit || 'YEAR',
        sex: report.sex || 'M',
        phone: report.phone || '',
        ref_doctor: report.ref_doctor || 'SELF',
        collection_date: report.collection_date || '',
        reported_date: report.reported_date || '',
        status: report.status || 'PENDING',
        notes: report.notes || '',
      });
      setSelectedPanelIds((report.panels || []).map((p) => p.panel_id));
      setPanelStates(report.panels || []);
    } else {
      const today = new Date();
      const dd = String(today.getDate()).padStart(2, '0');
      const mm = String(today.getMonth() + 1).padStart(2, '0');
      const yyyy = today.getFullYear();
      setForm((f) => ({
        ...f,
        collection_date: `${dd}/${mm}/${yyyy}`,
      }));
      const defaultCbc = allPanels.find((p) => p.code === 'CBC');
      if (defaultCbc) setSelectedPanelIds([defaultCbc.id]);
    }
  }, [report, allPanels]);

  const togglePanel = (pid) => {
    setSelectedPanelIds((prev) =>
      prev.includes(pid) ? prev.filter((id) => id !== pid) : [...prev, pid]
    );
  };

  const updateResultValue = (rpId, rrId, val) => {
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        return {
          ...p,
          results: p.results.map((r) =>
            r.id === rrId ? { ...r, result_value: val, source: 'MANUAL' } : r
          ),
        };
      })
    );
  };

  const updatePanelMeta = (rpId, key, val) => {
    setPanelStates((prev) =>
      prev.map((p) => (p.id === rpId ? { ...p, [key]: val } : p))
    );
  };

  const handleSave = async (autoCalculate = false, andPrint = false, newStatus = null) => {
    if (!form.patient_name.trim()) {
      setError('Patient Name is required');
      return;
    }
    setSaving(true);
    setError('');
    try {
      let saved;
      const payload = {
        ...form,
        age_value: Number(form.age_value || 0),
        status: newStatus || form.status,
        panel_ids: selectedPanelIds,
        panels: panelStates,
        auto_calculate: autoCalculate,
      };
      if (isNew) {
        saved = await api.createReport(payload);
      } else {
        saved = await api.updateReport(report.id, payload);
      }
      setPanelStates(saved.panels || []);
      setForm((f) => ({
        ...f,
        lab_no: saved.lab_no,
        status: saved.status,
        reported_date: saved.reported_date,
      }));
      onSaved(saved);
      if (andPrint) {
        onOpenPrint(saved);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop">
      <div className="modal-box">
        <div className="modal-header">
          <div>
            <strong style={{ fontSize: 16 }}>
              {isNew ? 'New Patient Registration & Test Selection' : `Edit Report — Lab No. ${form.lab_no}`}
            </strong>
          </div>
          <button className="btn secondary sm" onClick={onClose}>
            Close
          </button>
        </div>

        <div className="modal-body">
          {error && (
            <div className="card" style={{ background: '#fee2e2', color: '#991b1b', padding: 10 }}>
              {error}
            </div>
          )}

          <div className="card">
            <h4 style={{ margin: '0 0 12px 0' }}>Patient Details</h4>
            <div className="form-grid">
              <div>
                <label>Lab No. (Blank = Auto)</label>
                <input
                  value={form.lab_no}
                  onChange={(e) => setForm({ ...form, lab_no: e.target.value })}
                  placeholder="Auto"
                />
              </div>
              <div className="span-2">
                <label>Patient Name *</label>
                <input
                  value={form.patient_name}
                  onChange={(e) => setForm({ ...form, patient_name: e.target.value })}
                  placeholder="e.g. ASTHA MISHRA"
                />
              </div>
              <div>
                <label>Age</label>
                <div style={{ display: 'flex', gap: 6 }}>
                  <input
                    type="number"
                    value={form.age_value}
                    onChange={(e) => setForm({ ...form, age_value: e.target.value })}
                    placeholder="16"
                  />
                  <select
                    value={form.age_unit}
                    onChange={(e) => setForm({ ...form, age_unit: e.target.value })}
                    style={{ width: 100 }}
                  >
                    <option value="YEAR">YEAR</option>
                    <option value="MONTH">MONTH</option>
                    <option value="DAY">DAY</option>
                  </select>
                </div>
              </div>
              <div>
                <label>Sex (Auto picks Normal Range)</label>
                <select value={form.sex} onChange={(e) => setForm({ ...form, sex: e.target.value })}>
                  <option value="M">M (Male)</option>
                  <option value="F">F (Female)</option>
                  <option value="O">O (Other)</option>
                </select>
              </div>
              <div>
                <label>Ref. by Dr.</label>
                <input
                  list="doctor-list"
                  value={form.ref_doctor}
                  onChange={(e) => setForm({ ...form, ref_doctor: e.target.value })}
                  placeholder="RAMESH G"
                />
                <datalist id="doctor-list">
                  {(doctors || []).map((d) => (
                    <option key={d.id} value={d.name} />
                  ))}
                </datalist>
              </div>
              <div>
                <label>Collection Date</label>
                <input
                  value={form.collection_date}
                  onChange={(e) => setForm({ ...form, collection_date: e.target.value })}
                />
              </div>
              <div>
                <label>Phone (Optional)</label>
                <input
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="Mobile"
                />
              </div>
              <div>
                <label>Status</label>
                <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                  <option value="PENDING">PENDING</option>
                  <option value="IN_PROGRESS">IN_PROGRESS</option>
                  <option value="VERIFIED">VERIFIED</option>
                  <option value="PRINTED">PRINTED</option>
                </select>
              </div>
            </div>
          </div>

          <div className="card">
            <h4 style={{ margin: '0 0 10px 0' }}>Select Tests / Panels (Dynamic)</h4>
            <div className="panel-chip-grid">
              {allPanels.map((p) => {
                const active = selectedPanelIds.includes(p.id);
                return (
                  <button
                    key={p.id}
                    type="button"
                    className={`panel-chip ${active ? 'selected' : ''}`}
                    onClick={() => togglePanel(p.id)}
                  >
                    {active ? '✓ ' : '+ '}
                    {p.name} ({p.code})
                  </button>
                );
              })}
            </div>
            {!isNew && (
              <div style={{ marginTop: 10, fontSize: 12, color: '#64748b' }}>
                Tip: Panel add/remove karne ke baad &quot;Save &amp; Refresh&quot; dabayein taaki parameters load ho jayein.
              </div>
            )}
          </div>

          {!isNew &&
            panelStates.map((panel) => (
              <div key={panel.id} className="card">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    marginBottom: 12,
                    flexWrap: 'wrap',
                    gap: 8,
                  }}
                >
                  <h4 style={{ margin: 0 }}>{panel.panel_name_snapshot}</h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <label style={{ margin: 0 }}>Print Page Group:</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={panel.page_group || 1}
                      onChange={(e) => updatePanelMeta(panel.id, 'page_group', Number(e.target.value))}
                      style={{ width: 65 }}
                    />
                  </div>
                </div>

                {Boolean(panel.has_specimen_line) && (
                  <div className="form-grid" style={{ marginBottom: 12 }}>
                    <div>
                      <label>Specimen</label>
                      <input
                        value={panel.specimen || ''}
                        onChange={(e) => updatePanelMeta(panel.id, 'specimen', e.target.value)}
                      />
                    </div>
                    <div>
                      <label>Method</label>
                      <input
                        value={panel.method || ''}
                        onChange={(e) => updatePanelMeta(panel.id, 'method', e.target.value)}
                      />
                    </div>
                  </div>
                )}

                <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Parameter</th>
                      <th style={{ width: 220 }}>Result Value</th>
                      <th>Unit</th>
                      <th>Normal Range (Auto by Age/Sex)</th>
                      <th>Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(panel.results || []).map((r) => (
                      <tr key={r.id}>
                        <td>
                          {r.group_header && (
                            <div style={{ fontSize: 10, color: '#64748b', fontWeight: 700 }}>
                              {r.group_header}
                            </div>
                          )}
                          <strong>{r.parameter_name}</strong>
                          {r.formula && (
                            <span style={{ fontSize: 11, color: '#0284c7', marginLeft: 6 }}>
                              (Auto: {r.formula})
                            </span>
                          )}
                        </td>
                        <td>
                          {r.input_type === 'select' && (r.options || []).length > 0 ? (
                            <select
                              className={r.is_abnormal ? 'abnormal-input' : ''}
                              value={r.result_value || ''}
                              onChange={(e) => updateResultValue(panel.id, r.id, e.target.value)}
                            >
                              <option value="">-- Select --</option>
                              {r.options.map((opt) => (
                                <option key={opt} value={opt}>
                                  {opt}
                                </option>
                              ))}
                            </select>
                          ) : (
                            <input
                              className={r.is_abnormal ? 'abnormal-input' : ''}
                              value={r.result_value || ''}
                              onChange={(e) => updateResultValue(panel.id, r.id, e.target.value)}
                              placeholder="Enter value"
                            />
                          )}
                        </td>
                        <td>{r.unit}</td>
                        <td>
                          {r.normal_range_text}
                          {r.is_abnormal ? (
                            <span className="badge red" style={{ marginLeft: 6 }}>
                              {r.abnormal_flag || 'ABN'}
                            </span>
                          ) : null}
                        </td>
                        <td>
                          <span className={`badge ${r.source === 'MACHINE' ? 'blue' : 'gray'}`}>
                            {r.source === 'MACHINE' ? `MACHINE (${r.machine_name || 'Auto'})` : 'MANUAL'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                </div>

                {Boolean(panel.has_interpretation) && (
                  <div style={{ marginTop: 12 }}>
                    <label>Interpretation</label>
                    <input
                      value={panel.interpretation || ''}
                      onChange={(e) => updatePanelMeta(panel.id, 'interpretation', e.target.value)}
                    />
                  </div>
                )}

                {panel.comments !== undefined && panel.comments !== '' && (
                  <div style={{ marginTop: 10 }}>
                    <label>Comments</label>
                    <textarea
                      rows={3}
                      value={panel.comments || ''}
                      onChange={(e) => updatePanelMeta(panel.id, 'comments', e.target.value)}
                    />
                  </div>
                )}
              </div>
            ))}
        </div>

        <div className="modal-footer">
          <button className="btn secondary" onClick={onClose} disabled={saving}>
            Cancel
          </button>
          {!isNew && (
            <button
              className="btn secondary"
              onClick={() => handleSave(true, false)}
              disabled={saving}
              title="Auto-calculate MCV, MCH, MCHC, LDL, Bilirubin Indirect etc. where blank"
            >
              Auto-Calculate &amp; Save
            </button>
          )}
          <button className="btn" onClick={() => handleSave(false, false)} disabled={saving}>
            {isNew ? 'Create & Enter Results' : 'Save Changes'}
          </button>
          {!isNew && (
            <button
              className="btn success"
              onClick={() => handleSave(true, true, 'VERIFIED')}
              disabled={saving}
            >
              Verify &amp; Print Report
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
