import React, { useEffect, useState } from 'react';
import { api } from '../api';

const SAMPLE_HL7 = `MSH|^~\\&|MINDRAY|BC3000|LIS|LAB|20261113201300||ORU^R01|1001|P|2.3.1
PID|1||1||PATIENT NAME||20100101|F
OBR|1|1|1|CBC^Complete Blood Count
OBX|1|NM|HGB^Haemoglobin||12.1|gm%|12.0-15.0|N|||F
OBX|2|NM|WBC^WBC Count||6900|/cmm|4000-11000|N|||F
OBX|3|NM|PLT^Platelet count||144000|lac/cmm|150000-450000|L|||F
OBX|4|NM|RBC^RBC COUNT||3.42|million/cmm|4.2-5.4|L|||F
OBX|5|NM|HCT^PCV||34.7|%|37-47|L|||F
OBX|6|NM|RDW-CV^R.D.W.||17.5|%|10-15|H|||F
OBX|7|NM|NEU%^Neutrophils||42|%|55-70|L|||F
OBX|8|NM|LYM%^Lymphocytes||47|%|20-40|H|||F
OBX|9|NM|EOS%^Eosinophils||05|%|1-6|N|||F
OBX|10|NM|MON%^Monocytes||06|%|2-8|N|||F`;

const SAMPLE_ASTM = `H|\\^&|||ERBA-BIO|||||||P|1
P|1||1||PATIENT NAME
O|1|1||^^^LFT
R|1|^^^TBIL|2.4|mg/dl
R|2|^^^DBIL|0.8|mg/dl
R|3|^^^SGOT|68|U/L
R|4|^^^SGPT|84|U/L
R|5|^^^ALP|145|U/L
L|1|N`;

export default function MachineView({ panels, onRefreshDashboard }) {
  const [machines, setMachines] = useState([]);
  const [serialPorts, setSerialPorts] = useState([]);
  const [logs, setLogs] = useState([]);
  const [mappings, setMappings] = useState([]);

  const [newMachine, setNewMachine] = useState({
    name: '',
    protocol: 'HL7_TCP',
    host: '0.0.0.0',
    port: 5101,
    serial_port: 'COM3',
    baud_rate: 9600,
    is_enabled: 1,
    auto_verify: 0,
  });

  const [simProto, setSimProto] = useState('HL7');
  const [simPayload, setSimPayload] = useState(SAMPLE_HL7);
  const [simResult, setSimResult] = useState(null);

  const [newMap, setNewMap] = useState({ machine_code: '', parameter_id: '' });
  const [attachInputs, setAttachInputs] = useState({});

  const loadAll = async () => {
    const [mData, logData, mapData] = await Promise.all([
      api.listMachines(),
      api.listMachineLogs(),
      api.listMappings(),
    ]);
    setMachines(mData.machines || []);
    setSerialPorts(mData.serial_ports || []);
    setLogs(logData || []);
    setMappings(mapData || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const allParams = panels.flatMap((p) =>
    (p.parameters || []).map((pr) => ({ ...pr, panel_name: p.name }))
  );

  const handleAddMachine = async (e) => {
    e.preventDefault();
    await api.createMachine(newMachine);
    setNewMachine({
      name: '',
      protocol: 'HL7_TCP',
      host: '0.0.0.0',
      port: 5102,
      serial_port: 'COM3',
      baud_rate: 9600,
      is_enabled: 1,
      auto_verify: 0,
    });
    await loadAll();
    onRefreshDashboard?.();
  };

  const handleSimulate = async () => {
    const res = await api.simulateMachine({
      protocol: simProto,
      machine_name: simProto === 'HL7' ? 'Mindray CBC (Simulated)' : 'Erba Biochem (Simulated)',
      raw_payload: simPayload,
    });
    setSimResult(res);
    await loadAll();
    onRefreshDashboard?.();
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h2>Lab Machine Integration (Direct Analyzer Bridge)</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            HL7 (LAN TCP/IP), ASTM E1381/E1394, aur RS-232 COM Serial port se direct blood report auto-fill
          </span>
        </div>
        <button className="btn secondary" onClick={loadAll}>
          Refresh Status &amp; Logs
        </button>
      </div>

      <div className="card">
        <h4 style={{ marginTop: 0 }}>Configured Analyzers / Listeners</h4>
        {serialPorts.length > 0 && (
          <div style={{ marginBottom: 10, fontSize: 12, color: '#0369a1' }}>
            Detected Windows Serial COM Ports:{' '}
            {serialPorts.map((sp) => `${sp.device} (${sp.description})`).join(', ')}
          </div>
        )}
        <table className="data-table">
          <thead>
            <tr>
              <th>Machine Name</th>
              <th>Protocol</th>
              <th>Connection</th>
              <th>Live Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {machines.map((m) => (
              <tr key={m.id}>
                <td><strong>{m.name}</strong></td>
                <td><span className="badge blue">{m.protocol}</span></td>
                <td>
                  {m.protocol.endsWith('_TCP')
                    ? `TCP ${m.host}:${m.port}`
                    : `${m.serial_port} @ ${m.baud_rate} baud`}
                </td>
                <td>
                  <span className={`badge ${m.live_status?.startsWith('Listening') || m.live_status?.startsWith('Connected') ? 'green' : 'amber'}`}>
                    {m.live_status}
                  </span>
                  {m.last_error && (
                    <div style={{ fontSize: 11, color: '#dc2626' }}>{m.last_error}</div>
                  )}
                </td>
                <td style={{ display: 'flex', gap: 6 }}>
                  <button
                    className="btn secondary sm"
                    onClick={async () => {
                      await api.updateMachine(m.id, { ...m, is_enabled: m.is_enabled ? 0 : 1 });
                      await loadAll();
                    }}
                  >
                    {m.is_enabled ? 'Disable' : 'Enable'}
                  </button>
                  <button
                    className="btn danger sm"
                    onClick={async () => {
                      await api.deleteMachine(m.id);
                      await loadAll();
                    }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <form onSubmit={handleAddMachine} style={{ marginTop: 14, borderTop: '1px solid #e2e8f0', paddingTop: 12 }}>
          <div className="form-grid">
            <div>
              <label>New Machine Name</label>
              <input
                required
                value={newMachine.name}
                onChange={(e) => setNewMachine({ ...newMachine, name: e.target.value })}
                placeholder="e.g. Sysmex XN-350"
              />
            </div>
            <div>
              <label>Protocol</label>
              <select
                value={newMachine.protocol}
                onChange={(e) => setNewMachine({ ...newMachine, protocol: e.target.value })}
              >
                <option value="HL7_TCP">HL7 over LAN (TCP/IP)</option>
                <option value="ASTM_TCP">ASTM over LAN (TCP/IP)</option>
                <option value="ASTM_SERIAL">ASTM over RS-232 (COM Port)</option>
                <option value="KV_SERIAL">Key-Value / CSV Serial (COM Port)</option>
              </select>
            </div>
            {newMachine.protocol.endsWith('_TCP') ? (
              <div>
                <label>Listen TCP Port</label>
                <input
                  type="number"
                  value={newMachine.port}
                  onChange={(e) => setNewMachine({ ...newMachine, port: Number(e.target.value) })}
                />
              </div>
            ) : (
              <>
                <div>
                  <label>COM Port</label>
                  <input
                    value={newMachine.serial_port}
                    onChange={(e) => setNewMachine({ ...newMachine, serial_port: e.target.value })}
                    placeholder="COM3"
                  />
                </div>
                <div>
                  <label>Baud Rate</label>
                  <select
                    value={newMachine.baud_rate}
                    onChange={(e) => setNewMachine({ ...newMachine, baud_rate: Number(e.target.value) })}
                  >
                    <option value={9600}>9600</option>
                    <option value={19200}>19200</option>
                    <option value={38400}>38400</option>
                    <option value={115200}>115200</option>
                  </select>
                </div>
              </>
            )}
            <div style={{ display: 'flex', alignItems: 'flex-end' }}>
              <button className="btn" type="submit">
                + Add Machine
              </button>
            </div>
          </div>
        </form>
      </div>

      <div className="card">
        <h4 style={{ marginTop: 0 }}>Live Machine Simulator (Test Machine → Patient Report Auto-Fill)</h4>
        <div style={{ display: 'flex', gap: 8, marginBottom: 10, flexWrap: 'wrap' }}>
          <button
            className={`btn sm ${simProto === 'HL7' ? '' : 'secondary'}`}
            onClick={() => {
              setSimProto('HL7');
              setSimPayload(SAMPLE_HL7);
            }}
          >
            Load Sample HL7 CBC (Lab No. 1)
          </button>
          <button
            className={`btn sm ${simProto === 'ASTM' ? '' : 'secondary'}`}
            onClick={() => {
              setSimProto('ASTM');
              setSimPayload(SAMPLE_ASTM);
            }}
          >
            Load Sample ASTM LFT (Lab No. 1)
          </button>
        </div>
        <textarea
          rows={7}
          style={{ fontFamily: 'Consolas, monospace', fontSize: 12 }}
          value={simPayload}
          onChange={(e) => setSimPayload(e.target.value)}
        />
        <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 12 }}>
          <button className="btn success" onClick={handleSimulate}>
            Send Machine Packet Now
          </button>
          {simResult && (
            <span className={`badge ${simResult.status === 'MATCHED' ? 'green' : 'amber'}`}>
              {simResult.status} — Sample ID: {simResult.sample_id} — Updated {simResult.applied_count} parameters
            </span>
          )}
        </div>
      </div>

      <div className="card">
        <h4 style={{ marginTop: 0 }}>Recent Machine Packets &amp; Unmatched Queue</h4>
        <table className="data-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Machine</th>
              <th>Sample / Lab No.</th>
              <th>Status</th>
              <th>Parsed Values</th>
              <th>Manual Attach</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td style={{ fontSize: 12 }}>{log.received_at}</td>
                <td>{log.machine_name} <div style={{ fontSize: 11, color: '#64748b' }}>{log.protocol}</div></td>
                <td><strong>{log.sample_id || '-'}</strong></td>
                <td>
                  <span className={`badge ${log.status === 'MATCHED' ? 'green' : log.status === 'UNMATCHED' ? 'amber' : 'red'}`}>
                    {log.status}
                  </span>
                  {log.error_message && <div style={{ fontSize: 11, color: '#b45309' }}>{log.error_message}</div>}
                </td>
                <td style={{ fontSize: 11, maxWidth: 260, overflowWrap: 'anywhere' }}>{log.parsed_json}</td>
                <td>
                  <div style={{ display: 'flex', gap: 4 }}>
                    <input
                      style={{ width: 75 }}
                      placeholder="Lab No"
                      value={attachInputs[log.id] || ''}
                      onChange={(e) => setAttachInputs({ ...attachInputs, [log.id]: e.target.value })}
                    />
                    <button
                      className="btn sm"
                      onClick={async () => {
                        const targetNo = attachInputs[log.id];
                        if (!targetNo) return;
                        await api.attachMachineLog(log.id, targetNo);
                        await loadAll();
                      }}
                    >
                      Attach
                    </button>
                  </div>
                </td>
              </tr>
            ))}
            {logs.length === 0 && (
              <tr>
                <td colSpan={6} style={{ color: '#64748b' }}>
                  No machine packets received yet. Use the simulator above or connect your analyzer!
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h4 style={{ marginTop: 0 }}>Machine Code → Test Parameter Mapping</h4>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!newMap.machine_code || !newMap.parameter_id) return;
            await api.createMapping({
              machine_id: null,
              machine_code: newMap.machine_code,
              parameter_id: Number(newMap.parameter_id),
            });
            setNewMap({ machine_code: '', parameter_id: '' });
            await loadAll();
          }}
          style={{ display: 'flex', gap: 10, marginBottom: 12, flexWrap: 'wrap' }}
        >
          <input
            style={{ width: 200 }}
            placeholder="Analyzer Code (e.g. HGB)"
            value={newMap.machine_code}
            onChange={(e) => setNewMap({ ...newMap, machine_code: e.target.value })}
          />
          <select
            style={{ width: 340 }}
            value={newMap.parameter_id}
            onChange={(e) => setNewMap({ ...newMap, parameter_id: e.target.value })}
          >
            <option value="">-- Select Report Parameter --</option>
            {allParams.map((p) => (
              <option key={p.id} value={p.id}>
                {p.panel_name} → {p.name} ({p.code})
              </option>
            ))}
          </select>
          <button className="btn" type="submit">
            Add Mapping
          </button>
        </form>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {mappings.map((mp) => (
            <div
              key={mp.id}
              style={{
                border: '1px solid #cbd5e1',
                borderRadius: 6,
                padding: '4px 10px',
                fontSize: 12,
                background: '#f8fafc',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              <code>{mp.machine_code}</code> → <strong>{mp.parameter_name}</strong>
              <button
                style={{ border: 'none', background: 'none', color: '#dc2626', cursor: 'pointer', fontWeight: 700 }}
                onClick={async () => {
                  await api.deleteMapping(mp.id);
                  await loadAll();
                }}
              >
                ×
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
