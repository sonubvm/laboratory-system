import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../api';

export default function TestMasterView({
  panels,
  companies = [],
  microbiology = [],
  onRefresh,
  initialSubTab = 'master',
}) {
  const [subTab, setSubTab] = useState(initialSubTab);
  const [selectedId, setSelectedId] = useState(panels[0]?.id || null);
  const [panelSearch, setPanelSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');
  const [showNewPanel, setShowNewPanel] = useState(false);
  const [editingPanel, setEditingPanel] = useState(null);
  const [msg, setMsg] = useState('');

  // Order Arrange & Short Name batch drafts
  const [orderDraft, setOrderDraft] = useState({});
  const [shortDraft, setShortDraft] = useState({});
  const [priceDraft, setPriceDraft] = useState({});

  // Company Charges state
  const [selectedCompId, setSelectedCompId] = useState('');
  const [compForm, setCompForm] = useState({ code: '', name: '', discount_percent: 0 });
  const [compPriceDraft, setCompPriceDraft] = useState({});

  // Microbiology Master state
  const [mbForm, setMbForm] = useState({ item_type: 'ANTIBIOTIC', name: '', code: '', sort_order: 100 });

  useEffect(() => {
    setSubTab(initialSubTab === 'params' ? 'master' : initialSubTab);
  }, [initialSubTab]);

  useEffect(() => {
    const o = {};
    const s = {};
    const p = {};
    panels.forEach((pl) => {
      o[pl.id] = pl.sort_order ?? 100;
      s[pl.id] = pl.short_name || pl.code || '';
      p[pl.id] = pl.price ?? 0;
    });
    setOrderDraft(o);
    setShortDraft(s);
    setPriceDraft(p);
  }, [panels]);

  useEffect(() => {
    if (!selectedCompId && companies.length > 0) {
      setSelectedCompId(String(companies[0].id));
    }
  }, [companies]);

  useEffect(() => {
    const comp = companies.find((c) => String(c.id) === String(selectedCompId));
    setCompPriceDraft(comp?.panel_prices || {});
  }, [selectedCompId, companies]);

  const [newPanel, setNewPanel] = useState({
    code: '',
    short_name: '',
    name: '',
    category: 'General',
    panel_type: 'STANDARD',
    price: 200,
    has_specimen_line: false,
    default_specimen: 'Serum',
    default_method: '',
    has_interpretation: false,
    interpretation_template: '',
    comments_text: '',
    end_of_report_text: '',
    show_unit_column: true,
    page_break_before: false,
  });

  const [newParam, setNewParam] = useState({
    code: '',
    name: '',
    group_header: '',
    unit: '',
    input_type: 'numeric',
    options_str: '',
    default_value: '',
    formula: '',
    machine_code: '',
    low_all: '',
    high_all: '',
    display_all: '',
    low_m: '',
    high_m: '',
    display_m: '',
    low_f: '',
    high_f: '',
    display_f: '',
  });

  const categories = useMemo(
    () => Array.from(new Set(panels.map((p) => p.category || 'General'))).sort(),
    [panels]
  );

  const filteredPanels = useMemo(() => {
    const q = panelSearch.trim().toLowerCase();
    return panels.filter((p) => {
      if (catFilter && (p.category || 'General') !== catFilter) return false;
      if (!q) return true;
      return (
        String(p.name || '').toLowerCase().includes(q) ||
        String(p.code || '').toLowerCase().includes(q) ||
        String(p.short_name || '').toLowerCase().includes(q)
      );
    });
  }, [panels, panelSearch, catFilter]);

  const activePanel = panels.find((p) => p.id === selectedId) || filteredPanels[0] || panels[0];

  const handleCreatePanel = async (e) => {
    e.preventDefault();
    try {
      const created = await api.createPanel(newPanel);
      setShowNewPanel(false);
      setNewPanel({
        code: '',
        short_name: '',
        name: '',
        category: 'General',
        panel_type: 'STANDARD',
        price: 200,
        has_specimen_line: false,
        default_specimen: 'Serum',
        default_method: '',
        has_interpretation: false,
        interpretation_template: '',
        comments_text: '',
        end_of_report_text: '',
        show_unit_column: true,
        page_break_before: false,
      });
      await onRefresh();
      setSelectedId(created.id);
      setMsg(`Created test panel "${created.name}"`);
    } catch (err) {
      alert(err.message);
    }
  };

  const handleAddParam = async (e) => {
    e.preventDefault();
    if (!activePanel) return;
    const ranges = [];
    if (newParam.display_m || newParam.low_m || newParam.high_m) {
      ranges.push({
        sex: 'M',
        low_value: newParam.low_m || null,
        high_value: newParam.high_m || null,
        display_text: newParam.display_m || `${newParam.low_m} - ${newParam.high_m} ${newParam.unit}`.trim(),
      });
    }
    if (newParam.display_f || newParam.low_f || newParam.high_f) {
      ranges.push({
        sex: 'F',
        low_value: newParam.low_f || null,
        high_value: newParam.high_f || null,
        display_text: newParam.display_f || `${newParam.low_f} - ${newParam.high_f} ${newParam.unit}`.trim(),
      });
    }
    if (newParam.display_all || newParam.low_all || newParam.high_all || ranges.length === 0) {
      ranges.push({
        sex: 'ALL',
        low_value: newParam.low_all || null,
        high_value: newParam.high_all || null,
        display_text:
          newParam.display_all ||
          (newParam.low_all || newParam.high_all
            ? `${newParam.low_all} - ${newParam.high_all} ${newParam.unit}`.trim()
            : ''),
      });
    }

    try {
      await api.upsertParameter(activePanel.id, {
        code: newParam.code,
        name: newParam.name,
        group_header: newParam.group_header,
        unit: newParam.unit,
        input_type: newParam.input_type,
        options: newParam.options_str
          ? newParam.options_str.split(',').map((s) => s.trim()).filter(Boolean)
          : [],
        default_value: newParam.default_value,
        formula: newParam.formula,
        machine_code: newParam.machine_code,
        sort_order: (activePanel.parameters?.length || 0) * 10 + 10,
        reference_ranges: ranges,
      });
      setNewParam({
        code: '',
        name: '',
        group_header: '',
        unit: '',
        input_type: 'numeric',
        options_str: '',
        default_value: '',
        formula: '',
        machine_code: '',
        low_all: '',
        high_all: '',
        display_all: '',
        low_m: '',
        high_m: '',
        display_m: '',
        low_f: '',
        high_f: '',
        display_f: '',
      });
      await onRefresh();
      setMsg('Parameter added successfully');
    } catch (err) {
      alert(err.message);
    }
  };

  const handleSaveBatchOrderShort = async () => {
    const items = filteredPanels.map((p) => ({
      id: p.id,
      sort_order: Number(orderDraft[p.id] ?? p.sort_order ?? 100),
      short_name: shortDraft[p.id] ?? p.short_name ?? p.code,
      price: Number(priceDraft[p.id] ?? p.price ?? 0),
    }));
    const res = await api.batchUpdatePanelOrder(items);
    await onRefresh();
    setMsg(`Updated ${res.updated} test records (Order / Short Name / Rates)!`);
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h2>Test Master, Rates, Company Charges &amp; Microbiology</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Complete catalog ({panels.length} tests): Routine, Hormones, Culture (F7), Histopathology/Biopsy (F6), Company Rates &amp; Test Order Arrange
          </span>
        </div>
        <div className="topbar-actions">
          <button
            className="btn secondary sm"
            onClick={async () => {
              const res = await api.syncStandardCatalog();
              await onRefresh();
              setMsg(
                res.added_count > 0
                  ? `Synced ${res.added_count} standard tests into your Test Master!`
                  : 'All 220+ standard pathology tests are already present in your Test Master.'
              );
            }}
          >
            Sync Full 220+ Catalog
          </button>
          <button className="btn" onClick={() => setShowNewPanel(!showNewPanel)}>
            {showNewPanel ? 'Close New Test Form' : '+ Add New Test Panel'}
          </button>
        </div>
      </div>

      <div className="card" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', padding: 10 }}>
        <button className={`btn sm ${subTab === 'master' ? '' : 'secondary'}`} onClick={() => setSubTab('master')}>
          Test Master &amp; Parameters (F1 / F9)
        </button>
        <button className={`btn sm ${subTab === 'order' ? '' : 'secondary'}`} onClick={() => setSubTab('order')}>
          Test Order Arrange &amp; Rates
        </button>
        <button className={`btn sm ${subTab === 'short' ? '' : 'secondary'}`} onClick={() => setSubTab('short')}>
          Set Short Name
        </button>
        <button className={`btn sm ${subTab === 'company' ? '' : 'secondary'}`} onClick={() => setSubTab('company')}>
          Company Charges
        </button>
        <button className={`btn sm ${subTab === 'micro' ? '' : 'secondary'}`} onClick={() => setSubTab('micro')}>
          Microbiology Master
        </button>
      </div>

      {msg && (
        <div className="card" style={{ background: '#dcfce7', color: '#166534', padding: 10 }}>
          {msg}
        </div>
      )}

      {showNewPanel && (
        <form className="card" onSubmit={handleCreatePanel}>
          <h4 style={{ marginTop: 0 }}>Create New Test Panel</h4>
          <div className="form-grid">
            <div>
              <label>Test Code *</label>
              <input
                required
                value={newPanel.code}
                onChange={(e) => setNewPanel({ ...newPanel, code: e.target.value })}
                placeholder="e.g. THYROID"
              />
            </div>
            <div>
              <label>Short Name</label>
              <input
                value={newPanel.short_name}
                onChange={(e) => setNewPanel({ ...newPanel, short_name: e.target.value })}
                placeholder="e.g. TFT"
              />
            </div>
            <div className="span-2">
              <label>Report Heading / Test Name *</label>
              <input
                required
                value={newPanel.name}
                onChange={(e) => setNewPanel({ ...newPanel, name: e.target.value })}
                placeholder="e.g. THYROID PROFILE (T3, T4, TSH)"
              />
            </div>
            <div>
              <label>Category</label>
              <input
                value={newPanel.category}
                onChange={(e) => setNewPanel({ ...newPanel, category: e.target.value })}
              />
            </div>
            <div>
              <label>Report Format Type</label>
              <select
                value={newPanel.panel_type}
                onChange={(e) => setNewPanel({ ...newPanel, panel_type: e.target.value })}
              >
                <option value="STANDARD">STANDARD (Parameters &amp; Ranges)</option>
                <option value="CULTURE">CULTURE (Organism &amp; Antibiotics)</option>
                <option value="HISTOPATHOLOGY">HISTOPATHOLOGY / BIOPSY (HP)</option>
                <option value="NARRATIVE">NARRATIVE / OTHER REPORT</option>
                <option value="CHARGE">BILLING SERVICE CHARGE</option>
              </select>
            </div>
            <div>
              <label>Default Price (₹)</label>
              <input
                type="number"
                value={newPanel.price}
                onChange={(e) => setNewPanel({ ...newPanel, price: Number(e.target.value) })}
              />
            </div>
          </div>
          <div style={{ display: 'flex', gap: 16, marginTop: 12, flexWrap: 'wrap' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={newPanel.has_specimen_line}
                onChange={(e) => setNewPanel({ ...newPanel, has_specimen_line: e.target.checked })}
              />
              Show Specimen/Method Line
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={newPanel.has_interpretation}
                onChange={(e) => setNewPanel({ ...newPanel, has_interpretation: e.target.checked })}
              />
              Show Interpretation Field
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={newPanel.page_break_before}
                onChange={(e) => setNewPanel({ ...newPanel, page_break_before: e.target.checked })}
              />
              Print on Separate Page (Page Group 2)
            </label>
          </div>
          <div style={{ marginTop: 12 }}>
            <button className="btn success" type="submit">
              Save Test Panel
            </button>
          </div>
        </form>
      )}

      {/* Search bar shared across Test Master, Order Arrange, and Short Name */}
      {['master', 'order', 'short'].includes(subTab) && (
        <div className="card" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <input
            style={{ flex: '1 1 220px' }}
            placeholder="Search test name, short name, or code..."
            value={panelSearch}
            onChange={(e) => setPanelSearch(e.target.value)}
          />
          <select style={{ flex: '0 1 220px' }} value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
            <option value="">All Categories ({panels.length})</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      )}

      {subTab === 'master' && (
        <div className="master-split-grid">
          <div className="card" style={{ padding: 10, maxHeight: 720, overflowY: 'auto' }}>
            <div style={{ fontWeight: 700, padding: '6px 8px', fontSize: 13, color: '#475569' }}>
              AVAILABLE TESTS ({filteredPanels.length})
            </div>
            {filteredPanels.map((p) => (
              <button
                key={p.id}
                onClick={() => {
                  setSelectedId(p.id);
                  setEditingPanel(null);
                }}
                style={{
                  display: 'block',
                  width: '100%',
                  textAlign: 'left',
                  padding: '8px 10px',
                  border: 'none',
                  borderRadius: 6,
                  marginBottom: 4,
                  cursor: 'pointer',
                  background: activePanel?.id === p.id ? '#dbeafe' : 'transparent',
                  color: activePanel?.id === p.id ? '#1e3a8a' : '#0f172a',
                  fontWeight: activePanel?.id === p.id ? 700 : 500,
                }}
              >
                <div>{p.name}</div>
                <div style={{ fontSize: 11, color: '#64748b' }}>
                  {p.short_name || p.code} • {p.panel_type || 'STANDARD'} • ₹{Number(p.price || 0)}
                </div>
              </button>
            ))}
          </div>

          {activePanel && (
            <div>
              <div className="card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
                  <div>
                    <h3 style={{ margin: 0 }}>{activePanel.name}</h3>
                    <span style={{ fontSize: 12, color: '#64748b' }}>
                      Code: {activePanel.code} • Short: {activePanel.short_name || activePanel.code} • Type: {activePanel.panel_type || 'STANDARD'} • Rate: <strong>₹{activePanel.price}</strong>
                    </span>
                  </div>
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    <button
                      className="btn sm"
                      onClick={() => setEditingPanel(editingPanel ? null : { ...activePanel })}
                    >
                      {editingPanel ? 'Cancel Edit' : 'Edit Rate & Test Info'}
                    </button>
                    <button
                      className="btn danger sm"
                      onClick={async () => {
                        if (window.confirm(`Delete test panel "${activePanel.name}"?`)) {
                          await api.deletePanel(activePanel.id);
                          await onRefresh();
                        }
                      }}
                    >
                      Delete Panel
                    </button>
                  </div>
                </div>

                {editingPanel && (
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      await api.updatePanel(activePanel.id, editingPanel);
                      setEditingPanel(null);
                      await onRefresh();
                      setMsg(`Updated "${editingPanel.name}" (Rate: ₹${editingPanel.price})`);
                    }}
                    style={{
                      background: '#f8fafc',
                      border: '1px solid #cbd5e1',
                      borderRadius: 8,
                      padding: 12,
                      marginBottom: 14,
                    }}
                  >
                    <div className="form-grid">
                      <div>
                        <label>Default Test Price (₹) *</label>
                        <input
                          required
                          type="number"
                          min="0"
                          step="1"
                          value={editingPanel.price}
                          onChange={(e) => setEditingPanel({ ...editingPanel, price: Number(e.target.value) })}
                        />
                      </div>
                      <div>
                        <label>Test Name *</label>
                        <input
                          required
                          value={editingPanel.name}
                          onChange={(e) => setEditingPanel({ ...editingPanel, name: e.target.value })}
                        />
                      </div>
                      <div>
                        <label>Short Name</label>
                        <input
                          value={editingPanel.short_name || ''}
                          onChange={(e) => setEditingPanel({ ...editingPanel, short_name: e.target.value })}
                        />
                      </div>
                      <div>
                        <label>Sort Position</label>
                        <input
                          type="number"
                          value={editingPanel.sort_order ?? 100}
                          onChange={(e) => setEditingPanel({ ...editingPanel, sort_order: Number(e.target.value) })}
                        />
                      </div>
                      <div>
                        <label>Category</label>
                        <input
                          value={editingPanel.category}
                          onChange={(e) => setEditingPanel({ ...editingPanel, category: e.target.value })}
                        />
                      </div>
                      <div>
                        <label>Panel Type</label>
                        <select
                          value={editingPanel.panel_type || 'STANDARD'}
                          onChange={(e) => setEditingPanel({ ...editingPanel, panel_type: e.target.value })}
                        >
                          <option value="STANDARD">STANDARD</option>
                          <option value="CULTURE">CULTURE</option>
                          <option value="HISTOPATHOLOGY">HISTOPATHOLOGY</option>
                          <option value="NARRATIVE">NARRATIVE</option>
                          <option value="CHARGE">CHARGE</option>
                        </select>
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 16, marginTop: 10, flexWrap: 'wrap' }}>
                      <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <input
                          type="checkbox"
                          style={{ width: 'auto' }}
                          checked={Boolean(editingPanel.page_break_before)}
                          onChange={(e) => setEditingPanel({ ...editingPanel, page_break_before: e.target.checked })}
                        />
                        Print on Separate Page
                      </label>
                      <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <input
                          type="checkbox"
                          style={{ width: 'auto' }}
                          checked={Boolean(editingPanel.show_unit_column)}
                          onChange={(e) => setEditingPanel({ ...editingPanel, show_unit_column: e.target.checked })}
                        />
                        Show Unit Column
                      </label>
                    </div>
                    <div style={{ marginTop: 10 }}>
                      <button className="btn success sm" type="submit">
                        Save Rate &amp; Details
                      </button>
                    </div>
                  </form>
                )}

                {(!activePanel.panel_type || activePanel.panel_type === 'STANDARD') ? (
                  <div className="table-scroll">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Code</th>
                          <th>Parameter Name</th>
                          <th>Unit</th>
                          <th>Machine Code</th>
                          <th>Normal Ranges (M / F / All)</th>
                          <th>Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(activePanel.parameters || []).map((param) => (
                          <tr key={param.id}>
                            <td><code>{param.code}</code></td>
                            <td>
                              {param.group_header && (
                                <div style={{ fontSize: 10, color: '#64748b' }}>{param.group_header}</div>
                              )}
                              <strong>{param.name}</strong>
                              {param.formula && (
                                <div style={{ fontSize: 11, color: '#0284c7' }}>Formula: {param.formula}</div>
                              )}
                            </td>
                            <td>{param.unit}</td>
                            <td><code>{param.machine_code || '-'}</code></td>
                            <td>
                              {(param.reference_ranges || []).map((rr, idx) => (
                                <div key={idx} style={{ fontSize: 12 }}>
                                  <span className="badge gray">{rr.sex}</span> {rr.display_text || rr.abnormal_when_not_equal}
                                </div>
                              ))}
                            </td>
                            <td>
                              <button
                                className="btn danger sm"
                                onClick={async () => {
                                  await api.deleteParameter(param.id);
                                  await onRefresh();
                                }}
                              >
                                Remove
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div style={{ padding: 14, background: '#f8fafc', borderRadius: 8, fontSize: 13 }}>
                    This test uses the <strong>{activePanel.panel_type}</strong> format (edited dynamically inside each patient report).
                  </div>
                )}
              </div>

              {(!activePanel.panel_type || activePanel.panel_type === 'STANDARD') && (
                <form className="card" onSubmit={handleAddParam}>
                  <h4 style={{ marginTop: 0 }}>+ Add Parameter (F9) to {activePanel.name}</h4>
                  <div className="form-grid">
                    <div>
                      <label>Param Code *</label>
                      <input
                        required
                        value={newParam.code}
                        onChange={(e) => setNewParam({ ...newParam, code: e.target.value })}
                        placeholder="e.g. TSH"
                      />
                    </div>
                    <div>
                      <label>Display Name *</label>
                      <input
                        required
                        value={newParam.name}
                        onChange={(e) => setNewParam({ ...newParam, name: e.target.value })}
                        placeholder="e.g. Thyroid Stimulating Hormone"
                      />
                    </div>
                    <div>
                      <label>Unit</label>
                      <input
                        value={newParam.unit}
                        onChange={(e) => setNewParam({ ...newParam, unit: e.target.value })}
                        placeholder="e.g. uIU/ml"
                      />
                    </div>
                    <div>
                      <label>Machine Code (Analyzer)</label>
                      <input
                        value={newParam.machine_code}
                        onChange={(e) => setNewParam({ ...newParam, machine_code: e.target.value })}
                        placeholder="e.g. TSH"
                      />
                    </div>
                    <div>
                      <label>Input Type</label>
                      <select
                        value={newParam.input_type}
                        onChange={(e) => setNewParam({ ...newParam, input_type: e.target.value })}
                      >
                        <option value="numeric">Numeric</option>
                        <option value="select">Dropdown Preset</option>
                        <option value="text">Free Text</option>
                      </select>
                    </div>
                    <div>
                      <label>Sub-Header (Optional)</label>
                      <input
                        value={newParam.group_header}
                        onChange={(e) => setNewParam({ ...newParam, group_header: e.target.value })}
                        placeholder="e.g. DIFFERENTIAL COUNT"
                      />
                    </div>
                    <div>
                      <label>Formula (Optional)</label>
                      <input
                        value={newParam.formula}
                        onChange={(e) => setNewParam({ ...newParam, formula: e.target.value })}
                        placeholder="e.g. ({PCV} * 10) / {RBC}"
                      />
                    </div>
                    <div>
                      <label>Dropdown Options (Comma sep.)</label>
                      <input
                        value={newParam.options_str}
                        onChange={(e) => setNewParam({ ...newParam, options_str: e.target.value })}
                        placeholder="Negative, Positive"
                      />
                    </div>
                  </div>

                  <div className="form-grid" style={{ marginTop: 12 }}>
                    <div>
                      <label>General Normal Range (Low / High / Text)</label>
                      <div style={{ display: 'flex', gap: 4 }}>
                        <input placeholder="Low" value={newParam.low_all} onChange={(e) => setNewParam({ ...newParam, low_all: e.target.value })} />
                        <input placeholder="High" value={newParam.high_all} onChange={(e) => setNewParam({ ...newParam, high_all: e.target.value })} />
                        <input placeholder="Display e.g. 0.4 - 4.2" value={newParam.display_all} onChange={(e) => setNewParam({ ...newParam, display_all: e.target.value })} />
                      </div>
                    </div>
                    <div>
                      <label>Male Range (Optional override)</label>
                      <div style={{ display: 'flex', gap: 4 }}>
                        <input placeholder="Low" value={newParam.low_m} onChange={(e) => setNewParam({ ...newParam, low_m: e.target.value })} />
                        <input placeholder="High" value={newParam.high_m} onChange={(e) => setNewParam({ ...newParam, high_m: e.target.value })} />
                        <input placeholder="Display" value={newParam.display_m} onChange={(e) => setNewParam({ ...newParam, display_m: e.target.value })} />
                      </div>
                    </div>
                    <div>
                      <label>Female Range (Optional override)</label>
                      <div style={{ display: 'flex', gap: 4 }}>
                        <input placeholder="Low" value={newParam.low_f} onChange={(e) => setNewParam({ ...newParam, low_f: e.target.value })} />
                        <input placeholder="High" value={newParam.high_f} onChange={(e) => setNewParam({ ...newParam, high_f: e.target.value })} />
                        <input placeholder="Display" value={newParam.display_f} onChange={(e) => setNewParam({ ...newParam, display_f: e.target.value })} />
                      </div>
                    </div>
                  </div>

                  <div style={{ marginTop: 12 }}>
                    <button className="btn success" type="submit">
                      Add Parameter
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      )}

      {(subTab === 'order' || subTab === 'short') && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
            <div>
              <h4 style={{ margin: 0 }}>
                {subTab === 'order' ? 'Test Order Arrange & Master Rates' : 'Set Test Short Names'}
              </h4>
              <span style={{ fontSize: 12, color: '#64748b' }}>
                Edit Position numbers, Short Names, or Default Prices below and click Update.
              </span>
            </div>
            <button className="btn success" onClick={handleSaveBatchOrderShort}>
              Test Order Update
            </button>
          </div>
          <div className="table-scroll" style={{ maxHeight: 600, overflowY: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Test Name</th>
                  <th>Category</th>
                  <th>Type</th>
                  <th style={{ width: 110 }}>Position</th>
                  <th style={{ width: 130 }}>Short Name</th>
                  <th style={{ width: 120 }}>Rate (₹)</th>
                </tr>
              </thead>
              <tbody>
                {filteredPanels.map((p) => (
                  <tr key={p.id}>
                    <td><strong>{p.name}</strong></td>
                    <td>{p.category}</td>
                    <td><span className="badge blue">{p.panel_type || 'STANDARD'}</span></td>
                    <td>
                      <input
                        type="number"
                        value={orderDraft[p.id] ?? p.sort_order ?? 100}
                        onChange={(e) => setOrderDraft({ ...orderDraft, [p.id]: e.target.value })}
                      />
                    </td>
                    <td>
                      <input
                        value={shortDraft[p.id] ?? p.short_name ?? p.code}
                        onChange={(e) => setShortDraft({ ...shortDraft, [p.id]: e.target.value })}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        value={priceDraft[p.id] ?? p.price ?? 0}
                        onChange={(e) => setPriceDraft({ ...priceDraft, [p.id]: e.target.value })}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === 'company' && (
        <div>
          <form
            className="card"
            onSubmit={async (e) => {
              e.preventDefault();
              const created = await api.createCompany(compForm);
              setCompForm({ code: '', name: '', discount_percent: 0 });
              await onRefresh();
              setSelectedCompId(String(created.id));
              setMsg(`Saved Company Rate Card "${created.name}"`);
            }}
          >
            <h4 style={{ marginTop: 0 }}>Add / Update Company Rate Card (Company Charges)</h4>
            <div className="form-grid">
              <div>
                <label>Company Code *</label>
                <input
                  required
                  placeholder="e.g. ESIC"
                  value={compForm.code}
                  onChange={(e) => setCompForm({ ...compForm, code: e.target.value })}
                />
              </div>
              <div className="span-2">
                <label>Company / Panel Name *</label>
                <input
                  required
                  placeholder="e.g. ESIC Panel / Star Health TPA"
                  value={compForm.name}
                  onChange={(e) => setCompForm({ ...compForm, name: e.target.value })}
                />
              </div>
              <div>
                <label>Default % Discount</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={compForm.discount_percent}
                  onChange={(e) => setCompForm({ ...compForm, discount_percent: Number(e.target.value) })}
                />
              </div>
            </div>
            <div style={{ marginTop: 10 }}>
              <button className="btn success sm" type="submit">Save Company</button>
            </div>
          </form>

          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <label style={{ margin: 0 }}>Select Company:</label>
                <select value={selectedCompId} onChange={(e) => setSelectedCompId(e.target.value)} style={{ width: 260 }}>
                  {companies.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.discount_percent}% default disc.)
                    </option>
                  ))}
                </select>
              </div>
              <button
                className="btn success"
                onClick={async () => {
                  if (!selectedCompId) return;
                  await api.setCompanyPrices(selectedCompId, compPriceDraft);
                  await onRefresh();
                  setMsg('Company test-wise rate overrides saved!');
                }}
              >
                Save Company Test Rates
              </button>
            </div>

            <div className="table-scroll" style={{ maxHeight: 500, overflowY: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Test Name</th>
                    <th>Standard Rate (₹)</th>
                    <th style={{ width: 180 }}>Company Custom Price (₹)</th>
                  </tr>
                </thead>
                <tbody>
                  {panels.map((p) => (
                    <tr key={p.id}>
                      <td><strong>{p.name}</strong></td>
                      <td>₹{Number(p.price || 0)}</td>
                      <td>
                        <input
                          type="number"
                          placeholder="Auto / Default"
                          value={compPriceDraft[String(p.id)] ?? ''}
                          onChange={(e) =>
                            setCompPriceDraft((prev) => ({
                              ...prev,
                              [String(p.id)]: e.target.value === '' ? '' : Number(e.target.value),
                            }))
                          }
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {subTab === 'micro' && (
        <div>
          <form
            className="card"
            onSubmit={async (e) => {
              e.preventDefault();
              await api.upsertMicrobiology(mbForm);
              setMbForm({ ...mbForm, name: '', code: '' });
              await onRefresh();
              setMsg('Microbiology master item saved!');
            }}
          >
            <h4 style={{ marginTop: 0 }}>Microbiology Master (Organisms, Antibiotics, Specimens, Colony Counts)</h4>
            <div className="form-grid">
              <div>
                <label>Item Type</label>
                <select
                  value={mbForm.item_type}
                  onChange={(e) => setMbForm({ ...mbForm, item_type: e.target.value })}
                >
                  <option value="ANTIBIOTIC">ANTIBIOTIC</option>
                  <option value="ORGANISM">ORGANISM</option>
                  <option value="SPECIMEN">SPECIMEN</option>
                  <option value="COLONY_COUNT">COLONY_COUNT</option>
                </select>
              </div>
              <div className="span-2">
                <label>Name *</label>
                <input
                  required
                  placeholder="e.g. Cefoperazone + Sulbactam"
                  value={mbForm.name}
                  onChange={(e) => setMbForm({ ...mbForm, name: e.target.value })}
                />
              </div>
              <div>
                <label>Short Code</label>
                <input
                  placeholder="e.g. CFS"
                  value={mbForm.code}
                  onChange={(e) => setMbForm({ ...mbForm, code: e.target.value })}
                />
              </div>
            </div>
            <div style={{ marginTop: 10 }}>
              <button className="btn success sm" type="submit">Add Microbiology Item</button>
            </div>
          </form>

          <div className="card">
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Name</th>
                    <th>Code</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {microbiology.map((m) => (
                    <tr key={m.id}>
                      <td><span className="badge blue">{m.item_type}</span></td>
                      <td><strong>{m.name}</strong></td>
                      <td><code>{m.code || '-'}</code></td>
                      <td>
                        <button
                          className="btn danger sm"
                          onClick={async () => {
                            await api.deleteMicrobiology(m.id);
                            await onRefresh();
                          }}
                        >
                          Remove
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
