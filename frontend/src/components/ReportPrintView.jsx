import React from 'react';
import { getReportPdfUrl } from '../api';
import BarcodeSvg from './BarcodeSvg';

export default function ReportPrintView({ report, settings, onBack, onOpenReceipt }) {
  if (!report) return null;

  // Filter out pure CHARGE items from clinical report; group remaining panels by page_group
  const groupMap = new Map();
  (report.panels || []).forEach((p) => {
    const ptype = String(p.panel_type || p.panel_type_snapshot || 'STANDARD').toUpperCase();
    if (ptype === 'CHARGE') return;
    const pg = Number(p.page_group || 1);
    if (!groupMap.has(pg)) groupMap.set(pg, []);
    groupMap.get(pg).push(p);
  });
  const pages = Array.from(groupMap.keys())
    .sort((a, b) => a - b)
    .map((k) => groupMap.get(k));
  if (pages.length === 0) pages.push([]);

  const topGapMm = settings?.use_letterhead_gap ? Number(settings.letterhead_top_mm || 30) : 12;

  const formatAge = () => {
    const v = Number(report.age_value);
    const numStr = Number.isInteger(v) ? String(v) : String(report.age_value);
    return `${numStr} ${report.age_unit || 'YEAR'}   / ${report.sex || 'M'}`;
  };

  return (
    <div>
      <div className="topbar no-print">
        <div>
          <h2>Print Preview — Lab No. {report.lab_no} ({report.patient_name})</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            Exact A4 clinical layout • Abnormal values automatically bolded
          </span>
        </div>
        <div className="topbar-actions">
          <button className="btn secondary" onClick={onBack}>
            Back to Reports
          </button>
          {onOpenReceipt && (
            <button className="btn secondary" onClick={() => onOpenReceipt(report)}>
              Print Bill / Receipt
            </button>
          )}
          <a
            className="btn secondary"
            href={getReportPdfUrl(report.id, true)}
            target="_blank"
            rel="noreferrer"
            style={{ textDecoration: 'none' }}
          >
            Download PDF
          </a>
          {settings?.enable_sms_whatsapp !== 0 && (
            <button
              className="btn secondary"
              onClick={() => {
                const abnormalList = (report.panels || [])
                  .flatMap((p) => p.results || [])
                  .filter((r) => r.is_abnormal && r.result_value)
                  .map((r) => `- ${r.parameter_name}: *${r.result_value}* ${r.unit || ''} (Ref: ${r.normal_range_text || '-'})`)
                  .slice(0, 8);
                const tpl = settings?.sms_template || '';
                const customIntro = tpl
                  ? tpl
                      .replaceAll('{patient_name}', report.patient_name || '')
                      .replaceAll('{lab_no}', report.lab_no || '')
                      .replaceAll('{lab_name}', settings?.lab_name || 'DIAGNOSTIC LABORATORY')
                      .replaceAll('{net_amount}', String(report.net_amount ?? 0))
                      .replaceAll('{due_amount}', String(report.due_amount ?? 0))
                  : `Lab Report Ready — Lab No. *${report.lab_no}*`;
                const lines = [
                  `*${settings?.lab_name || 'DIAGNOSTIC LABORATORY'}*`,
                  customIntro,
                  `Patient: *${report.patient_name}* (${report.age_value} ${report.age_unit}/${report.sex})`,
                  `Ref. by Dr.: ${report.ref_doctor}`,
                  ...(abnormalList.length ? ['', '*Key Findings:*', ...abnormalList] : ['', 'All tested parameters are within normal limits.']),
                ];
                const phone = (report.phone || '').replace(/\D/g, '');
                const url = `https://wa.me/${phone.length === 10 ? `91${phone}` : phone}?text=${encodeURIComponent(lines.join('\n'))}`;
                window.open(url, '_blank', 'noopener,noreferrer');
              }}
            >
              WhatsApp / SMS Share
            </button>
          )}
          <button className="btn success" onClick={() => window.print()}>
            Print Report (A4)
          </button>
        </div>
      </div>

      <div className="print-workspace">
        {pages.map((panels, pageIdx) => {
          const pageRepDate = panels[0]?.reported_at || report.reported_date;
          return (
            <div
              key={pageIdx}
              className="a4-page"
              style={{
                '--top-gap': `${topGapMm}mm`,
                ...(settings?.print_font_size ? { fontSize: `${Number(settings.print_font_size)}px` } : {}),
              }}
            >
              <div>
                {Boolean(settings?.show_lab_header) && (
                  <div className="a4-lab-header">
                    <h1>{settings.lab_name}</h1>
                    {settings.tagline && <p>{settings.tagline}</p>}
                    {(settings.address || settings.phone) && (
                      <p>{[settings.address, settings.phone].filter(Boolean).join(' | ')}</p>
                    )}
                  </div>
                )}

                <div className="a4-patient-box">
                  <div>
                    <div className="a4-kv-row">
                      <span>Pat&apos; Name</span>
                      <span>:</span>
                      <span>{String(report.patient_name || '').toUpperCase()}</span>
                    </div>
                    <div className="a4-kv-row">
                      <span>Age/Sex</span>
                      <span>:</span>
                      <span>{formatAge()}</span>
                    </div>
                    <div className="a4-kv-row">
                      <span>Ref. by Dr.</span>
                      <span>:</span>
                      <span>{String(report.ref_doctor || '').toUpperCase()}</span>
                    </div>
                  </div>
                  <div>
                    <div className="a4-kv-row">
                      <span>Lab No.</span>
                      <span>:</span>
                      <span>{report.lab_no}</span>
                    </div>
                    <div className="a4-kv-row">
                      <span>Collection Date</span>
                      <span>:</span>
                      <span>{report.collection_date}</span>
                    </div>
                    <div className="a4-kv-row">
                      <span>Reported Date</span>
                      <span>:</span>
                      <span>{pageRepDate}</span>
                    </div>
                  </div>
                </div>

                {panels.map((panel) => {
                  const ptype = String(panel.panel_type || panel.panel_type_snapshot || 'STANDARD').toUpperCase();
                  const showUnit = Boolean(panel.show_unit_column);
                  let lastGroup = '';
                  const cdata = panel.culture_data || {};
                  const ndata = panel.narrative_data || {};

                  return (
                    <div key={panel.id} className="a4-panel-block">
                      <div className="a4-panel-title">
                        {String(panel.panel_name_snapshot || '').toUpperCase()}
                      </div>

                      {ptype === 'CULTURE' ? (
                        <div style={{ fontSize: 12.5, lineHeight: 1.55 }}>
                          <table className="a4-result-table">
                            <tbody>
                              {(cdata.specimen || panel.specimen) && (
                                <tr>
                                  <td className="a4-col-param">Specimen</td>
                                  <td className="a4-col-colon">:</td>
                                  <td colSpan={3}>{cdata.specimen || panel.specimen}</td>
                                </tr>
                              )}
                              {panel.method && (
                                <tr>
                                  <td className="a4-col-param">Method</td>
                                  <td className="a4-col-colon">:</td>
                                  <td colSpan={3}>{panel.method}</td>
                                </tr>
                              )}
                              {cdata.gram_stain && (
                                <tr>
                                  <td className="a4-col-param">Gram Stain / Smear</td>
                                  <td className="a4-col-colon">:</td>
                                  <td colSpan={3}>{cdata.gram_stain}</td>
                                </tr>
                              )}
                              {cdata.colony_count && (
                                <tr>
                                  <td className="a4-col-param">Colony Count / Growth</td>
                                  <td className="a4-col-colon">:</td>
                                  <td colSpan={3}>{cdata.colony_count}</td>
                                </tr>
                              )}
                              {cdata.organism && (
                                <tr>
                                  <td className="a4-col-param">Organism Isolated</td>
                                  <td className="a4-col-colon">:</td>
                                  <td colSpan={3} className="a4-abnormal">{cdata.organism}</td>
                                </tr>
                              )}
                            </tbody>
                          </table>

                          {(cdata.antibiotics || []).length > 0 && (
                            <div style={{ marginTop: 10 }}>
                              <div style={{ fontWeight: 700, marginBottom: 4, textDecoration: 'underline' }}>
                                ANTIBIOTIC SENSITIVITY PATTERN
                              </div>
                              <table className="a4-result-table" style={{ borderTop: '1px solid #111' }}>
                                <thead>
                                  <tr>
                                    <th style={{ width: '50%' }}>Antibiotic</th>
                                    <th style={{ width: '30%' }}>Sensitivity</th>
                                    <th style={{ width: '20%' }}>MIC / Note</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {cdata.antibiotics.map((ab, idx) => {
                                    const s = String(ab.sensitivity || 'S').toUpperCase();
                                    const label = s === 'S' ? 'SENSITIVE (S)' : s === 'I' ? 'INTERMEDIATE (I)' : 'RESISTANT (R)';
                                    return (
                                      <tr key={idx}>
                                        <td>{ab.name}</td>
                                        <td style={{ fontWeight: s === 'S' ? 700 : 400 }}>{label}</td>
                                        <td>{ab.mic || ''}</td>
                                      </tr>
                                    );
                                  })}
                                </tbody>
                              </table>
                            </div>
                          )}
                          {cdata.growth_notes && (
                            <div style={{ marginTop: 8, fontSize: 12 }}>
                              <strong>Note:</strong> {cdata.growth_notes}
                            </div>
                          )}
                        </div>
                      ) : ptype === 'HISTOPATHOLOGY' || ptype === 'NARRATIVE' ? (
                        <div style={{ fontSize: 12.5, lineHeight: 1.55 }}>
                          {[
                            ['Specimen Received', ndata.specimen || panel.specimen],
                            ['Clinical History', ndata.clinical_history],
                            ['Gross Examination', ndata.gross],
                            ['Microscopic Examination', ndata.microscopic],
                            ['IMPRESSION / DIAGNOSIS', ndata.impression || panel.interpretation],
                            ['Advice / Notes', ndata.notes],
                          ]
                            .filter(([, body]) => String(body || '').trim())
                            .map(([heading, body], idx) => {
                              const isImp = heading.startsWith('IMPRESSION');
                              return (
                                <div key={idx} style={{ marginBottom: 8 }}>
                                  <div style={{ fontWeight: 700, marginBottom: 2 }}>{heading}:</div>
                                  <div style={{ paddingLeft: 8, fontWeight: isImp ? 700 : 400, whiteSpace: 'pre-wrap' }}>
                                    {body}
                                  </div>
                                </div>
                              );
                            })}
                        </div>
                      ) : (
                        <table className="a4-result-table">
                          <thead>
                            <tr>
                              <th className="a4-col-param">PARAMETER</th>
                              <th className="a4-col-colon"></th>
                              <th className="a4-col-res">RESULT</th>
                              <th className="a4-col-unit">{showUnit ? 'UNIT' : ''}</th>
                              <th className="a4-col-norm">NORMAL RANGE</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(panel.specimen || panel.method) && (
                              <tr>
                                <td className="a4-col-param">
                                  {panel.specimen ? `Specimen :${panel.specimen}, Method` : 'Method'}
                                </td>
                                <td className="a4-col-colon">:</td>
                                <td className="a4-col-res" colSpan={3}>
                                  {panel.method}
                                </td>
                              </tr>
                            )}

                            {(panel.results || []).map((r) => {
                              const showGroup = r.group_header && r.group_header !== lastGroup;
                              if (r.group_header) lastGroup = r.group_header;
                              return (
                                <React.Fragment key={r.id}>
                                  {showGroup && (
                                    <tr className="a4-group-row">
                                      <td colSpan={5}>{r.group_header}</td>
                                    </tr>
                                  )}
                                  <tr>
                                    <td className="a4-col-param">{r.parameter_name}</td>
                                    <td className="a4-col-colon">:</td>
                                    <td className={`a4-col-res ${r.is_abnormal ? 'a4-abnormal' : ''}`}>
                                      {r.result_value}
                                    </td>
                                    <td className="a4-col-unit">{showUnit ? r.unit : ''}</td>
                                    <td className="a4-col-norm">{r.normal_range_text}</td>
                                  </tr>
                                </React.Fragment>
                              );
                            })}

                            {panel.interpretation && (
                              <tr>
                                <td className="a4-col-param" style={{ paddingTop: 8 }}>
                                  Interpretation
                                </td>
                                <td className="a4-col-colon" style={{ paddingTop: 8 }}>
                                  :
                                </td>
                                <td className="a4-col-res" colSpan={3} style={{ paddingTop: 8 }}>
                                  {panel.interpretation}
                                </td>
                              </tr>
                            )}
                          </tbody>
                        </table>
                      )}

                      {panel.comments && (
                        <div className="a4-comments">
                          <div style={{ marginBottom: 4 }}>Comments:</div>
                          {panel.comments.split('\n').map((line, i) => (
                            <div key={i} className="a4-comments-line">
                              {line}
                            </div>
                          ))}
                        </div>
                      )}

                      {panel.end_of_report_text && (
                        <div className="a4-eor">{panel.end_of_report_text}</div>
                      )}
                    </div>
                  );
                })}
              </div>

              <div className="a4-footer">
                {Boolean(settings?.show_signatures) && (
                  <div className="a4-signatures">
                    <span>{settings.technician_name || 'Lab Technician'}</span>
                    {settings.second_doctor_name && (
                      <span>
                        {[settings.second_doctor_name, settings.second_doctor_qual].filter(Boolean).join(' - ')}
                      </span>
                    )}
                    <span>
                      {[settings.pathologist_name, settings.pathologist_qual].filter(Boolean).join(' - ')}
                    </span>
                  </div>
                )}
                <div className="a4-footer-line">
                  {Boolean(settings?.show_barcode) && (
                    <BarcodeSvg text={String(report.lab_no || '0')} height={34} barWidth={1.65} />
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
