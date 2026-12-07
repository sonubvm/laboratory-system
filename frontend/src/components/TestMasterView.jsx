import React, { useState } from 'react';
import { api } from '../api';

export default function TestMasterView({ panels, onRefresh }) {
  const [selectedId, setSelectedId] = useState(panels[0]?.id || null);
  const [showNewPanel, setShowNewPanel] = useState(false);
  const [editingPanel, setEditingPanel] = useState(null);
  const [newPanel, setNewPanel] = useState({
    code: '',
    name: '',
    category: 'General',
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
  const [msg, setMsg] = useState('');

  const activePanel = panels.find((p) => p.id === selectedId) || panels[0];

  const handleCreatePanel = async (e) => {
    e.preventDefault();
    try {
      const created = await api.createPanel(newPanel);
      setShowNewPanel(false);
      setNewPanel({
        code: '',
        name: '',
        category: 'General',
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

  return (
    <div>
      <div className="topbar">
        <div>
          <h2>Dynamic Test Master &amp; Reference Ranges</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Yahan se aap koi bhi naya test, parameter, unit, formula, aur Male/Female normal range add ya edit kar sakte hain
          </span>
        </div>
        <button className="btn" onClick={() => setShowNewPanel(!showNewPanel)}>
          {showNewPanel ? 'Close New Test Form' : '+ Add New Test Panel'}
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
              <label>Short Code *</label>
              <input
                required
                value={newPanel.code}
                onChange={(e) => setNewPanel({ ...newPanel, code: e.target.value })}
                placeholder="e.g. THYROID"
              />
            </div>
            <div>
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

      <div className="master-split-grid">
        <div className="card" style={{ padding: 10 }}>
          <div style={{ fontWeight: 700, padding: '6px 8px', fontSize: 13, color: '#475569' }}>
            AVAILABLE TESTS ({panels.length})
          </div>
          {panels.map((p) => (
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
                padding: '9px 10px',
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
                {p.code} • {p.parameters?.length || 0} parameters • ₹{Number(p.price || 0)}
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
                    Code: {activePanel.code} • Category: {activePanel.category} • Default Rate: <strong>₹{activePanel.price}</strong>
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
                      <label>Code *</label>
                      <input
                        required
                        value={editingPanel.code}
                        onChange={(e) => setEditingPanel({ ...editingPanel, code: e.target.value })}
                      />
                    </div>
                    <div>
                      <label>Category</label>
                      <input
                        value={editingPanel.category}
                        onChange={(e) => setEditingPanel({ ...editingPanel, category: e.target.value })}
                      />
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
            </div>

            <form className="card" onSubmit={handleAddParam}>
              <h4 style={{ marginTop: 0 }}>+ Add Parameter to {activePanel.name}</h4>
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
          </div>
        )}
      </div>
    </div>
  );
}
