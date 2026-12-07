import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../api';

export default function ReportEditorModal({
  report,
  allPanels,
  doctors,
  onClose,
  onSaved,
  onOpenPrint,
  onOpenReceipt,
  onDoctorAdded,
}) {
  const isNew = !report;
  const [form, setForm] = useState({
    lab_no: '',
    patient_name: '',
    age_value: '',
    age_unit: 'YEAR',
    sex: 'M',
    phone: '',
    address: '',
    doctor_id: '',
    ref_doctor: 'SELF',
    collection_date: '',
    reported_date: '',
    status: 'PENDING',
    discount_amount: 0,
    paid_amount: '',
    paid_touched: false,
    payment_mode: 'CASH',
    commission_percent: '',
    notes: '',
  });
  const [selectedPanelIds, setSelectedPanelIds] = useState([]);
  const [panelPrices, setPanelPrices] = useState({});
  const [panelStates, setPanelStates] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const [showQuickDoc, setShowQuickDoc] = useState(false);
  const [quickDoc, setQuickDoc] = useState({ name: '', qualification: '', phone: '', commission_percent: 20 });

  useEffect(() => {
    if (report) {
      setForm({
        lab_no: report.lab_no || '',
        patient_name: report.patient_name || '',
        age_value: report.age_value ?? '',
        age_unit: report.age_unit || 'YEAR',
        sex: report.sex || 'M',
        phone: report.phone || '',
        address: report.address || '',
        doctor_id: report.doctor_id ? String(report.doctor_id) : '',
        ref_doctor: report.ref_doctor || 'SELF',
        collection_date: report.collection_date || '',
        reported_date: report.reported_date || '',
        status: report.status || 'PENDING',
        discount_amount: report.discount_amount ?? 0,
        paid_amount: report.paid_amount ?? 0,
        paid_touched: true,
        payment_mode: report.payment_mode || 'CASH',
        commission_percent: report.commission_percent ?? '',
        notes: report.notes || '',
      });
      setSelectedPanelIds((report.panels || []).map((p) => p.panel_id));
      const pMap = {};
      (report.panels || []).forEach((p) => {
        pMap[p.panel_id] = p.price_snapshot ?? 0;
      });
      setPanelPrices(pMap);
      setPanelStates(report.panels || []);
    } else {
      const today = new Date();
      const dd = String(today.getDate()).padStart(2, '0');
      const mm = String(today.getMonth() + 1).padStart(2, '0');
      const yyyy = today.getFullYear();
      const defaultDoc = doctors.find((d) => d.name === 'RAMESH G') || doctors[0];
      setForm((f) => ({
        ...f,
        collection_date: `${dd}/${mm}/${yyyy}`,
        doctor_id: defaultDoc ? String(defaultDoc.id) : '',
        ref_doctor: defaultDoc ? defaultDoc.name : 'SELF',
        commission_percent: defaultDoc ? defaultDoc.commission_percent : 0,
      }));
      const defaultCbc = allPanels.find((p) => p.code === 'CBC');
      if (defaultCbc) {
        setSelectedPanelIds([defaultCbc.id]);
        setPanelPrices({ [defaultCbc.id]: Number(defaultCbc.price || 0) });
      }
    }
  }, [report, allPanels, doctors]);

  const billingPreview = useMemo(() => {
    const gross = selectedPanelIds.reduce((sum, pid) => {
      const p = allPanels.find((x) => x.id === pid);
      const custom = panelPrices[pid];
      const val = custom !== undefined && custom !== '' ? Number(custom) : Number(p?.price || 0);
      return sum + (Number.isFinite(val) ? val : 0);
    }, 0);
    const disc = Math.max(0, Math.min(gross, Number(form.discount_amount || 0)));
    const net = Math.max(0, gross - disc);
    const paid = form.paid_touched && form.paid_amount !== '' ? Math.max(0, Number(form.paid_amount)) : net;
    const due = Math.max(0, net - paid);

    const doc = doctors.find((d) => String(d.id) === String(form.doctor_id));
    const commRate = form.commission_percent !== '' ? Number(form.commission_percent) : Number(doc?.commission_percent || 0);
    const commAmt = doc?.commission_type === 'FIXED' ? (net > 0 ? commRate : 0) : (net * commRate) / 100;

    return {
      gross: Math.round(gross * 100) / 100,
      disc: Math.round(disc * 100) / 100,
      net: Math.round(net * 100) / 100,
      paid: Math.round(paid * 100) / 100,
      due: Math.round(due * 100) / 100,
      commRate: Math.round(commRate * 100) / 100,
      commAmt: Math.round(commAmt * 100) / 100,
    };
  }, [selectedPanelIds, panelPrices, allPanels, form.discount_amount, form.paid_amount, form.paid_touched, form.doctor_id, form.commission_percent, doctors]);

  const togglePanel = (pid) => {
    const isRemoving = selectedPanelIds.includes(pid);
    setSelectedPanelIds((prev) =>
      isRemoving ? prev.filter((id) => id !== pid) : [...prev, pid]
    );
    if (!isRemoving) {
      const master = allPanels.find((x) => x.id === pid);
      setPanelPrices((prev) => ({
        ...prev,
        [pid]: prev[pid] !== undefined ? prev[pid] : Number(master?.price || 0),
      }));
    }
  };

  const updateDynamicPanelPrice = (pid, val) => {
    setPanelPrices((prev) => ({ ...prev, [pid]: val }));
    setPanelStates((prev) =>
      prev.map((p) => (p.panel_id === pid ? { ...p, price_snapshot: val === '' ? 0 : Number(val) } : p))
    );
  };

  const handleDoctorSelect = (docIdStr) => {
    const doc = doctors.find((d) => String(d.id) === docIdStr);
    setForm((f) => ({
      ...f,
      doctor_id: docIdStr,
      ref_doctor: doc ? doc.name : 'SELF',
      commission_percent: doc ? doc.commission_percent : 0,
    }));
  };

  const handleQuickCreateDoctor = async () => {
    if (!quickDoc.name.trim()) return;
    try {
      const created = await api.createDoctor(quickDoc);
      await onDoctorAdded?.();
      setForm((f) => ({
        ...f,
        doctor_id: String(created.id),
        ref_doctor: created.name,
        commission_percent: created.commission_percent,
      }));
      setShowQuickDoc(false);
      setQuickDoc({ name: '', qualification: '', phone: '', commission_percent: 20 });
    } catch (err) {
      alert(err.message);
    }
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

  const getDlcSum = (panel) => {
    const dlcCodes = ['NEU', 'LYM', 'EOS', 'MON', 'BAND', 'BAS'];
    const rows = (panel.results || []).filter((r) => dlcCodes.includes(r.parameter_code));
    if (rows.length === 0) return null;
    const anyEntered = rows.some((r) => String(r.result_value || '').trim() !== '');
    if (!anyEntered) return null;
    return rows.reduce((s, r) => s + (parseFloat(r.result_value) || 0), 0);
  };

  const handleSave = async (autoCalculate = false, nextView = null, newStatus = null) => {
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
        doctor_id: form.doctor_id ? Number(form.doctor_id) : null,
        discount_amount: Number(form.discount_amount || 0),
        paid_amount: form.paid_touched && form.paid_amount !== '' ? Number(form.paid_amount) : null,
        commission_percent: form.commission_percent !== '' ? Number(form.commission_percent) : null,
        status: newStatus || form.status,
        panel_ids: selectedPanelIds,
        panel_prices: panelPrices,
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
        paid_amount: saved.paid_amount,
        paid_touched: true,
        commission_percent: saved.commission_percent,
      }));
      onSaved(saved);
      if (nextView === 'print') onOpenPrint(saved);
      if (nextView === 'receipt') onOpenReceipt(saved);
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
              {isNew ? 'New Patient Registration, Billing & Tests' : `Edit Report — Lab No. ${form.lab_no}`}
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
            <h4 style={{ margin: '0 0 12px 0' }}>Patient &amp; Referring Doctor Details</h4>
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
                <label>
                  Referring Doctor{' '}
                  <button
                    type="button"
                    style={{ border: 'none', background: 'none', color: '#2563eb', fontWeight: 700, cursor: 'pointer', padding: 0 }}
                    onClick={() => setShowQuickDoc(!showQuickDoc)}
                  >
                    {showQuickDoc ? '(Cancel)' : '+ Add New Dr.'}
                  </button>
                </label>
                <select value={form.doctor_id} onChange={(e) => handleDoctorSelect(e.target.value)}>
                  <option value="">-- Select Doctor --</option>
                  {(doctors || []).map((d) => (
                    <option key={d.id} value={String(d.id)}>
                      {d.name} ({d.commission_type === 'FIXED' ? `₹${d.commission_percent}` : `${d.commission_percent}%`})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label>Collection Date</label>
                <input
                  value={form.collection_date}
                  onChange={(e) => setForm({ ...form, collection_date: e.target.value })}
                />
              </div>
              <div>
                <label>Phone (For WhatsApp Share)</label>
                <input
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="10-digit mobile"
                />
              </div>
              <div>
                <label>Report Status</label>
                <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                  <option value="PENDING">PENDING</option>
                  <option value="IN_PROGRESS">IN_PROGRESS</option>
                  <option value="VERIFIED">VERIFIED</option>
                  <option value="PRINTED">PRINTED</option>
                </select>
              </div>
            </div>

            {showQuickDoc && (
              <div style={{ marginTop: 12, padding: 12, background: '#f8fafc', borderRadius: 8, border: '1px solid #cbd5e1' }}>
                <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 8 }}>Quick Add Referring Doctor</div>
                <div className="form-grid">
                  <input
                    placeholder="Doctor Name *"
                    value={quickDoc.name}
                    onChange={(e) => setQuickDoc({ ...quickDoc, name: e.target.value })}
                  />
                  <input
                    placeholder="Qualification (e.g. MBBS)"
                    value={quickDoc.qualification}
                    onChange={(e) => setQuickDoc({ ...quickDoc, qualification: e.target.value })}
                  />
                  <input
                    type="number"
                    placeholder="Commission %"
                    value={quickDoc.commission_percent}
                    onChange={(e) => setQuickDoc({ ...quickDoc, commission_percent: Number(e.target.value) })}
                  />
                  <button type="button" className="btn success" onClick={handleQuickCreateDoctor}>
                    Save Doctor
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="card">
            <h4 style={{ margin: '0 0 10px 0' }}>Select Tests / Panels (Dynamic Rates)</h4>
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
                    {p.name} (₹{Number(p.price || 0)})
                  </button>
                );
              })}
            </div>

            {selectedPanelIds.length > 0 && (
              <div style={{ marginTop: 14, borderTop: '1px solid #e2e8f0', paddingTop: 10 }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 6 }}>
                  Report-Wise Test Price Setting (Is patient ke liye rate change kar sakte hain):
                </div>
                <div className="form-grid">
                  {selectedPanelIds.map((pid) => {
                    const p = allPanels.find((x) => x.id === pid);
                    if (!p) return null;
                    const priceVal = panelPrices[pid] !== undefined ? panelPrices[pid] : Number(p.price || 0);
                    return (
                      <div key={pid} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, background: '#f8fafc', padding: '6px 10px', borderRadius: 6, border: '1px solid #cbd5e1' }}>
                        <span style={{ fontSize: 12, fontWeight: 600 }}>{p.name}</span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                          <span style={{ fontSize: 12 }}>₹</span>
                          <input
                            type="number"
                            min="0"
                            step="1"
                            style={{ width: 85, padding: '4px 6px' }}
                            value={priceVal}
                            onChange={(e) => updateDynamicPanelPrice(pid, e.target.value)}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {!isNew && (
              <div style={{ marginTop: 10, fontSize: 12, color: '#64748b' }}>
                Tip: Panel add/remove karne ke baad &quot;Save Changes&quot; dabayein taaki parameters aur bill update ho jayein.
              </div>
            )}
          </div>

          <div className="card billing-summary-box">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
              <h4 style={{ margin: 0 }}>Billing &amp; Doctor Commission Calculation</h4>
              <button
                type="button"
                className="btn secondary sm"
                onClick={() => setForm((f) => ({ ...f, paid_amount: billingPreview.net, paid_touched: false }))}
              >
                Auto-Sync Paid = Net (₹{billingPreview.net.toFixed(0)})
              </button>
            </div>
            <div className="form-grid">
              <div>
                <label>Test Gross Total (₹)</label>
                <input readOnly value={`₹${billingPreview.gross.toFixed(2)}`} style={{ background: '#f1f5f9', fontWeight: 700 }} />
              </div>
              <div>
                <label>Discount (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={form.discount_amount}
                  onChange={(e) => setForm({ ...form, discount_amount: e.target.value })}
                />
              </div>
              <div>
                <label>Net Payable (₹)</label>
                <input readOnly value={`₹${billingPreview.net.toFixed(2)}`} style={{ background: '#e0f2fe', fontWeight: 700, color: '#0369a1' }} />
              </div>
              <div>
                <label>Paid Amount (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={form.paid_touched ? form.paid_amount : billingPreview.net}
                  onChange={(e) => setForm({ ...form, paid_amount: e.target.value, paid_touched: true })}
                />
              </div>
              <div>
                <label>Balance Due (₹)</label>
                <input
                  readOnly
                  value={`₹${billingPreview.due.toFixed(2)}`}
                  style={{
                    background: billingPreview.due > 0 ? '#fee2e2' : '#dcfce7',
                    fontWeight: 700,
                    color: billingPreview.due > 0 ? '#991b1b' : '#166534',
                  }}
                />
              </div>
              <div>
                <label>Payment Mode</label>
                <select value={form.payment_mode} onChange={(e) => setForm({ ...form, payment_mode: e.target.value })}>
                  <option value="CASH">CASH</option>
                  <option value="UPI">UPI</option>
                  <option value="CARD">CARD</option>
                  <option value="DUE">DUE (Credit)</option>
                </select>
              </div>
              <div>
                <label>Dr. Commission (%)</label>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  value={form.commission_percent}
                  onChange={(e) => setForm({ ...form, commission_percent: e.target.value })}
                />
              </div>
              <div>
                <label>Dr. Commission Amount</label>
                <input readOnly value={`₹${billingPreview.commAmt.toFixed(2)}`} style={{ background: '#fef3c7', fontWeight: 700, color: '#92400e' }} />
              </div>
            </div>
          </div>

          {!isNew &&
            panelStates.map((panel) => {
              const dlcSum = getDlcSum(panel);
              return (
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
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      <h4 style={{ margin: 0 }}>{panel.panel_name_snapshot}</h4>
                      {dlcSum !== null && (
                        <span className={`badge ${Math.abs(dlcSum - 100) < 0.01 ? 'green' : 'amber'}`}>
                          DLC Sum: {dlcSum}% {Math.abs(dlcSum - 100) < 0.01 ? '✓' : '(Should be 100%)'}
                        </span>
                      )}
                    </div>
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
              );
            })}
        </div>

        <div className="modal-footer">
          <button className="btn secondary" onClick={onClose} disabled={saving}>
            Cancel
          </button>
          {!isNew && (
            <>
              <button
                className="btn secondary"
                onClick={() => handleSave(true, false)}
                disabled={saving}
              >
                Auto-Calculate &amp; Save
              </button>
              <button
                className="btn secondary"
                onClick={() => handleSave(false, 'receipt')}
                disabled={saving}
              >
                Save &amp; Print Receipt
              </button>
            </>
          )}
          <button className="btn" onClick={() => handleSave(false, null)} disabled={saving}>
            {isNew ? 'Create & Enter Results' : 'Save Changes'}
          </button>
          {!isNew && (
            <button
              className="btn success"
              onClick={() => handleSave(true, 'print', 'VERIFIED')}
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
