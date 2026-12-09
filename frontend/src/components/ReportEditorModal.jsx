import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../api';

export default function ReportEditorModal({
  report,
  allPanels,
  doctors,
  companies = [],
  microbiology = [],
  initialPanelType = '',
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
    company_id: '',
    company_name: 'GENERAL',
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
  const [panelSearch, setPanelSearch] = useState('');
  const [panelTypeFilter, setPanelTypeFilter] = useState(initialPanelType || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const [showQuickDoc, setShowQuickDoc] = useState(false);
  const [quickDoc, setQuickDoc] = useState({ name: '', qualification: '', phone: '', commission_percent: 20 });

  const mbOrganisms = useMemo(
    () => microbiology.filter((m) => m.item_type === 'ORGANISM'),
    [microbiology]
  );
  const mbSpecimens = useMemo(
    () => microbiology.filter((m) => m.item_type === 'SPECIMEN'),
    [microbiology]
  );
  const mbColonyCounts = useMemo(
    () => microbiology.filter((m) => m.item_type === 'COLONY_COUNT'),
    [microbiology]
  );
  const mbAntibiotics = useMemo(
    () => microbiology.filter((m) => m.item_type === 'ANTIBIOTIC'),
    [microbiology]
  );

  const getCompanyPriceForPanel = (panel, compIdStr) => {
    const base = Number(panel?.price || 0);
    const comp = companies.find((c) => String(c.id) === String(compIdStr));
    if (!comp) return base;
    const custom = comp.panel_prices?.[String(panel.id)];
    if (custom !== undefined && custom !== null && custom !== '') {
      return Math.round(Number(custom) * 100) / 100;
    }
    const disc = Number(comp.discount_percent || 0);
    if (disc > 0) {
      return Math.round(Math.max(0, base * (1 - disc / 100)) * 100) / 100;
    }
    return base;
  };

  useEffect(() => {
    setPanelTypeFilter(initialPanelType || '');
  }, [initialPanelType]);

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
        company_id: report.company_id ? String(report.company_id) : '',
        company_name: report.company_name || 'GENERAL',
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
      const defaultComp = companies.find((c) => c.is_default) || companies[0];
      const compIdStr = defaultComp ? String(defaultComp.id) : '';
      setForm((f) => ({
        ...f,
        collection_date: `${dd}/${mm}/${yyyy}`,
        doctor_id: defaultDoc ? String(defaultDoc.id) : '',
        ref_doctor: defaultDoc ? defaultDoc.name : 'SELF',
        commission_percent: defaultDoc ? defaultDoc.commission_percent : 0,
        company_id: compIdStr,
        company_name: defaultComp ? defaultComp.name : 'GENERAL',
      }));
      if (initialPanelType) {
        const firstMatch = allPanels.find(
          (p) => String(p.panel_type || 'STANDARD').toUpperCase() === initialPanelType.toUpperCase()
        );
        if (firstMatch) {
          setSelectedPanelIds([firstMatch.id]);
          setPanelPrices({ [firstMatch.id]: getCompanyPriceForPanel(firstMatch, compIdStr) });
        }
      } else {
        const defaultCbc = allPanels.find((p) => p.code === 'CBC');
        if (defaultCbc) {
          setSelectedPanelIds([defaultCbc.id]);
          setPanelPrices({ [defaultCbc.id]: getCompanyPriceForPanel(defaultCbc, compIdStr) });
        }
      }
    }
  }, [report, allPanels, doctors, companies, initialPanelType]);

  const filteredPanels = useMemo(() => {
    const q = panelSearch.trim().toLowerCase();
    return allPanels.filter((p) => {
      const ptype = String(p.panel_type || 'STANDARD').toUpperCase();
      if (panelTypeFilter && ptype !== panelTypeFilter) return false;
      if (!q) return true;
      return (
        String(p.name || '').toLowerCase().includes(q) ||
        String(p.short_name || '').toLowerCase().includes(q) ||
        String(p.code || '').toLowerCase().includes(q) ||
        String(p.category || '').toLowerCase().includes(q)
      );
    });
  }, [allPanels, panelSearch, panelTypeFilter]);

  const billingPreview = useMemo(() => {
    const gross = selectedPanelIds.reduce((sum, pid) => {
      const p = allPanels.find((x) => x.id === pid);
      const custom = panelPrices[pid];
      const val =
        custom !== undefined && custom !== ''
          ? Number(custom)
          : getCompanyPriceForPanel(p, form.company_id);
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
  }, [selectedPanelIds, panelPrices, allPanels, form.company_id, form.discount_amount, form.paid_amount, form.paid_touched, form.doctor_id, form.commission_percent, doctors, companies]);

  const togglePanel = (pid) => {
    const isRemoving = selectedPanelIds.includes(pid);
    setSelectedPanelIds((prev) =>
      isRemoving ? prev.filter((id) => id !== pid) : [...prev, pid]
    );
    if (!isRemoving) {
      const master = allPanels.find((x) => x.id === pid);
      setPanelPrices((prev) => ({
        ...prev,
        [pid]: prev[pid] !== undefined ? prev[pid] : getCompanyPriceForPanel(master, form.company_id),
      }));
    }
  };

  const updateDynamicPanelPrice = (pid, val) => {
    setPanelPrices((prev) => ({ ...prev, [pid]: val }));
    setPanelStates((prev) =>
      prev.map((p) => (p.panel_id === pid ? { ...p, price_snapshot: val === '' ? 0 : Number(val) } : p))
    );
  };

  const handleCompanySelect = (compIdStr) => {
    const comp = companies.find((c) => String(c.id) === compIdStr);
    setForm((f) => ({
      ...f,
      company_id: compIdStr,
      company_name: comp ? comp.name : 'GENERAL',
    }));
    // Re-price currently selected panels according to chosen company rate card
    const nextPrices = {};
    selectedPanelIds.forEach((pid) => {
      const master = allPanels.find((x) => x.id === pid);
      if (master) {
        nextPrices[pid] = getCompanyPriceForPanel(master, compIdStr);
      }
    });
    setPanelPrices((prev) => ({ ...prev, ...nextPrices }));
    setPanelStates((prev) =>
      prev.map((p) =>
        nextPrices[p.panel_id] !== undefined ? { ...p, price_snapshot: nextPrices[p.panel_id] } : p
      )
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

  const updateCultureField = (rpId, key, val) => {
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        return {
          ...p,
          culture_data: { ...(p.culture_data || {}), [key]: val },
        };
      })
    );
  };

  const addAntibioticRow = (rpId, abName) => {
    if (!abName) return;
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        const curr = p.culture_data?.antibiotics || [];
        if (curr.some((x) => x.name === abName)) return p;
        return {
          ...p,
          culture_data: {
            ...(p.culture_data || {}),
            antibiotics: [...curr, { name: abName, sensitivity: 'S', mic: '' }],
          },
        };
      })
    );
  };

  const addDefaultAntibioticPanel = (rpId) => {
    const starter = mbAntibiotics.slice(0, 10).map((a) => ({ name: a.name, sensitivity: 'S', mic: '' }));
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        const curr = p.culture_data?.antibiotics || [];
        const existingNames = new Set(curr.map((x) => x.name));
        const merged = [...curr, ...starter.filter((x) => !existingNames.has(x.name))];
        return {
          ...p,
          culture_data: { ...(p.culture_data || {}), antibiotics: merged },
        };
      })
    );
  };

  const updateAntibioticRow = (rpId, idx, field, val) => {
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        const curr = [...(p.culture_data?.antibiotics || [])];
        curr[idx] = { ...curr[idx], [field]: val };
        return {
          ...p,
          culture_data: { ...(p.culture_data || {}), antibiotics: curr },
        };
      })
    );
  };

  const removeAntibioticRow = (rpId, idx) => {
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        const curr = (p.culture_data?.antibiotics || []).filter((_, i) => i !== idx);
        return {
          ...p,
          culture_data: { ...(p.culture_data || {}), antibiotics: curr },
        };
      })
    );
  };

  const updateNarrativeField = (rpId, key, val) => {
    setPanelStates((prev) =>
      prev.map((p) => {
        if (p.id !== rpId) return p;
        return {
          ...p,
          narrative_data: { ...(p.narrative_data || {}), [key]: val },
        };
      })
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
        company_id: form.company_id ? Number(form.company_id) : null,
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
              {isNew ? "New Patient Registration (F2), Billing & Tests" : `Edit Report — Lab No. ${form.lab_no}`}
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
            <h4 style={{ margin: '0 0 12px 0' }}>Patient, Referring Doctor &amp; Company Rate Card</h4>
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
                  placeholder="e.g. RAJESH KUMAR"
                />
              </div>
              <div>
                <label>Age</label>
                <div style={{ display: 'flex', gap: 6 }}>
                  <input
                    type="number"
                    value={form.age_value}
                    onChange={(e) => setForm({ ...form, age_value: e.target.value })}
                    placeholder="28"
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
                <label>Company / Rate Card (Company Charges)</label>
                <select value={form.company_id} onChange={(e) => handleCompanySelect(e.target.value)}>
                  <option value="">GENERAL (Standard Rate)</option>
                  {companies.map((c) => (
                    <option key={c.id} value={String(c.id)}>
                      {c.name} {Number(c.discount_percent || 0) > 0 ? `(-${c.discount_percent}%)` : ''}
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
                <label>Phone (WhatsApp / SMS)</label>
                <input
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  placeholder="10-digit mobile"
                />
              </div>
              <div>
                <label>Address (Optional)</label>
                <input
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  placeholder="City / Area"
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
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
              <h4 style={{ margin: 0 }}>
                Select Tests / Profiles ({selectedPanelIds.length} selected out of {allPanels.length})
              </h4>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {[
                  ['', 'All'],
                  ['STANDARD', 'Pathology'],
                  ['HISTOPATHOLOGY', 'HP Test (F6)'],
                  ['CULTURE', 'Culture (F7)'],
                  ['NARRATIVE', 'Others (F8)'],
                  ['CHARGE', 'Charges'],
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
            </div>

            <div style={{ marginBottom: 10 }}>
              <input
                placeholder="Search test by Name, Short Name (e.g. CBC, TFT, HB, WIDAL, PSA, FNAC, BIOPSY, URINE)..."
                value={panelSearch}
                onChange={(e) => setPanelSearch(e.target.value)}
              />
            </div>

            <div className="panel-chip-grid" style={{ maxHeight: 220, overflowY: 'auto', padding: 4, border: '1px solid #e2e8f0', borderRadius: 8 }}>
              {filteredPanels.map((p) => {
                const active = selectedPanelIds.includes(p.id);
                const effPrice = getCompanyPriceForPanel(p, form.company_id);
                return (
                  <button
                    key={p.id}
                    type="button"
                    className={`panel-chip ${active ? 'selected' : ''}`}
                    onClick={() => togglePanel(p.id)}
                  >
                    {active ? '✓ ' : '+ '}
                    {p.name} ({p.short_name || p.code}) • ₹{effPrice}
                  </button>
                );
              })}
              {filteredPanels.length === 0 && (
                <div style={{ fontSize: 12, color: '#64748b', padding: 8 }}>
                  No tests match your search. Clear filter or add new test in Test Master.
                </div>
              )}
            </div>

            {selectedPanelIds.length > 0 && (
              <div style={{ marginTop: 14, borderTop: '1px solid #e2e8f0', paddingTop: 10 }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 6 }}>
                  Report-Wise Test Price Setting (Is patient ke liye rate dynamically edit kar sakte hain):
                </div>
                <div className="form-grid">
                  {selectedPanelIds.map((pid) => {
                    const p = allPanels.find((x) => x.id === pid);
                    if (!p) return null;
                    const priceVal = panelPrices[pid] !== undefined ? panelPrices[pid] : getCompanyPriceForPanel(p, form.company_id);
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
                Tip: Test add/remove karne ke baad &quot;Save Changes&quot; dabayein taaki parameters aur bill update ho jayein.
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
              const ptype = String(panel.panel_type || panel.panel_type_snapshot || 'STANDARD').toUpperCase();
              const dlcSum = ptype === 'STANDARD' ? getDlcSum(panel) : null;
              const cdata = panel.culture_data || {};
              const ndata = panel.narrative_data || {};

              if (ptype === 'CHARGE') {
                return (
                  <div key={panel.id} className="card" style={{ background: '#f8fafc' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong>{panel.panel_name_snapshot} (Service Charge)</strong>
                      <span className="badge blue">₹{Number(panel.price_snapshot || 0).toFixed(0)}</span>
                    </div>
                  </div>
                );
              }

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
                      <span className="badge blue">{ptype}</span>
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

                  {/* CULTURE & ANTIBIOTIC SENSITIVITY EDITOR (F7) */}
                  {ptype === 'CULTURE' && (
                    <div>
                      <div className="form-grid" style={{ marginBottom: 12 }}>
                        <div>
                          <label>Specimen</label>
                          <select
                            value={cdata.specimen || panel.specimen || ''}
                            onChange={(e) => updateCultureField(panel.id, 'specimen', e.target.value)}
                          >
                            <option value="">-- Select Specimen --</option>
                            {mbSpecimens.map((s) => (
                              <option key={s.id} value={s.name}>{s.name}</option>
                            ))}
                          </select>
                        </div>
                        <div>
                          <label>Custom / Method</label>
                          <input
                            value={panel.method || ''}
                            onChange={(e) => updatePanelMeta(panel.id, 'method', e.target.value)}
                          />
                        </div>
                        <div>
                          <label>Gram Stain / Smear Findings</label>
                          <input
                            value={cdata.gram_stain || ''}
                            onChange={(e) => updateCultureField(panel.id, 'gram_stain', e.target.value)}
                            placeholder="e.g. Occasional pus cells seen"
                          />
                        </div>
                        <div>
                          <label>Colony Count / Growth</label>
                          <select
                            value={cdata.colony_count || ''}
                            onChange={(e) => updateCultureField(panel.id, 'colony_count', e.target.value)}
                          >
                            <option value="">-- Select Colony Count --</option>
                            {mbColonyCounts.map((c) => (
                              <option key={c.id} value={c.name}>{c.name}</option>
                            ))}
                          </select>
                        </div>
                        <div className="span-2">
                          <label>Organism Isolated (Select from Microbiology Master)</label>
                          <select
                            value={cdata.organism || ''}
                            onChange={(e) => updateCultureField(panel.id, 'organism', e.target.value)}
                          >
                            <option value="">-- Select Organism --</option>
                            {mbOrganisms.map((o) => (
                              <option key={o.id} value={o.name}>{o.name}</option>
                            ))}
                          </select>
                        </div>
                      </div>

                      <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: 10 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8, flexWrap: 'wrap', gap: 8 }}>
                          <strong>Antibiotic Sensitivity Pattern (S / I / R)</strong>
                          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                            <select
                              style={{ width: 230 }}
                              defaultValue=""
                              onChange={(e) => {
                                if (e.target.value) {
                                  addAntibioticRow(panel.id, e.target.value);
                                  e.target.value = '';
                                }
                              }}
                            >
                              <option value="">+ Add Antibiotic...</option>
                              {mbAntibiotics.map((a) => (
                                <option key={a.id} value={a.name}>{a.name}</option>
                              ))}
                            </select>
                            <button
                              type="button"
                              className="btn secondary sm"
                              onClick={() => addDefaultAntibioticPanel(panel.id)}
                            >
                              + Load Common 10 Antibiotics
                            </button>
                          </div>
                        </div>

                        {(cdata.antibiotics || []).length > 0 && (
                          <div className="table-scroll">
                            <table className="data-table">
                              <thead>
                                <tr>
                                  <th>Antibiotic</th>
                                  <th style={{ width: 180 }}>Sensitivity</th>
                                  <th style={{ width: 140 }}>MIC / Zone Note</th>
                                  <th style={{ width: 80 }}>Remove</th>
                                </tr>
                              </thead>
                              <tbody>
                                {(cdata.antibiotics || []).map((ab, idx) => (
                                  <tr key={idx}>
                                    <td><strong>{ab.name}</strong></td>
                                    <td>
                                      <select
                                        value={ab.sensitivity || 'S'}
                                        onChange={(e) => updateAntibioticRow(panel.id, idx, 'sensitivity', e.target.value)}
                                      >
                                        <option value="S">SENSITIVE (S)</option>
                                        <option value="I">INTERMEDIATE (I)</option>
                                        <option value="R">RESISTANT (R)</option>
                                      </select>
                                    </td>
                                    <td>
                                      <input
                                        value={ab.mic || ''}
                                        onChange={(e) => updateAntibioticRow(panel.id, idx, 'mic', e.target.value)}
                                        placeholder="Optional"
                                      />
                                    </td>
                                    <td>
                                      <button
                                        type="button"
                                        className="btn danger sm"
                                        onClick={() => removeAntibioticRow(panel.id, idx)}
                                      >
                                        ✕
                                      </button>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}

                        <div style={{ marginTop: 10 }}>
                          <label>Growth / Microbiologist Notes</label>
                          <textarea
                            rows={2}
                            value={cdata.growth_notes || ''}
                            onChange={(e) => updateCultureField(panel.id, 'growth_notes', e.target.value)}
                            placeholder="Optional clinical note..."
                          />
                        </div>
                      </div>
                    </div>
                  )}

                  {/* HISTOPATHOLOGY / BIOPSY / NARRATIVE EDITOR (F6 / F8) */}
                  {(ptype === 'HISTOPATHOLOGY' || ptype === 'NARRATIVE') && (
                    <div className="form-grid">
                      <div>
                        <label>Specimen Received</label>
                        <input
                          value={ndata.specimen ?? panel.specimen ?? ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'specimen', e.target.value)}
                        />
                      </div>
                      <div>
                        <label>Clinical History</label>
                        <input
                          value={ndata.clinical_history || ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'clinical_history', e.target.value)}
                          placeholder="Brief clinical indication"
                        />
                      </div>
                      <div className="span-2">
                        <label>Gross Examination</label>
                        <textarea
                          rows={2}
                          value={ndata.gross || ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'gross', e.target.value)}
                        />
                      </div>
                      <div className="span-2">
                        <label>Microscopic Examination</label>
                        <textarea
                          rows={3}
                          value={ndata.microscopic || ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'microscopic', e.target.value)}
                        />
                      </div>
                      <div className="span-2">
                        <label>IMPRESSION / DIAGNOSIS</label>
                        <textarea
                          rows={2}
                          value={ndata.impression || ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'impression', e.target.value)}
                        />
                      </div>
                      <div className="span-2">
                        <label>Advice / Notes</label>
                        <input
                          value={ndata.notes || ''}
                          onChange={(e) => updateNarrativeField(panel.id, 'notes', e.target.value)}
                        />
                      </div>
                    </div>
                  )}

                  {/* STANDARD NUMERIC / DROPDOWN PARAMETER EDITOR */}
                  {ptype === 'STANDARD' && (
                    <>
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
                    </>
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
