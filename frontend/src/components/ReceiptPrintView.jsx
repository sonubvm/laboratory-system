import React from 'react';
import BarcodeSvg from './BarcodeSvg';

export default function ReceiptPrintView({ report, settings, onBack }) {
  if (!report) return null;

  return (
    <div>
      <div className="topbar no-print">
        <div>
          <h2>Bill / Payment Receipt — Lab No. {report.lab_no}</h2>
          <span style={{ color: '#64748b', fontSize: 13 }}>
            A5 / Thermal friendly clinical billing receipt
          </span>
        </div>
        <div className="topbar-actions">
          <button className="btn secondary" onClick={onBack}>
            Back
          </button>
          <button className="btn success" onClick={() => window.print()}>
            Print Receipt
          </button>
        </div>
      </div>

      <div className="print-workspace">
        <div className="receipt-sheet">
          <div style={{ textAlign: 'center', borderBottom: '1.5px solid #000', paddingBottom: 8, marginBottom: 10 }}>
            <h2 style={{ margin: 0, fontSize: 18 }}>{settings?.lab_name || 'DIAGNOSTIC LABORATORY'}</h2>
            {settings?.tagline && <div style={{ fontSize: 11 }}>{settings.tagline}</div>}
            <div style={{ fontSize: 11 }}>
              {[settings?.address, settings?.phone].filter(Boolean).join(' • ')}
            </div>
            <div style={{ marginTop: 6, fontWeight: 700, letterSpacing: 1 }}>BILL / PAYMENT RECEIPT</div>
          </div>

          <div className="receipt-meta">
            <div><strong>Lab No.:</strong> {report.lab_no}</div>
            <div><strong>Date:</strong> {report.collection_date}</div>
            <div><strong>Patient:</strong> {report.patient_name}</div>
            <div><strong>Age / Sex:</strong> {report.age_value} {report.age_unit} / {report.sex}</div>
            <div><strong>Ref. by Dr.:</strong> {report.ref_doctor}</div>
            <div><strong>Payment Mode:</strong> {report.payment_mode}</div>
          </div>

          <table className="receipt-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Test / Investigation Name</th>
                <th style={{ textAlign: 'right' }}>Amount (₹)</th>
              </tr>
            </thead>
            <tbody>
              {(report.panels || []).map((p, idx) => (
                <tr key={p.id}>
                  <td>{idx + 1}</td>
                  <td>{p.panel_name_snapshot}</td>
                  <td style={{ textAlign: 'right' }}>₹{Number(p.price_snapshot || 0).toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="receipt-totals">
            <div><span>Gross Total:</span><strong>₹{Number(report.gross_amount || 0).toFixed(2)}</strong></div>
            <div><span>Discount:</span><strong>- ₹{Number(report.discount_amount || 0).toFixed(2)}</strong></div>
            <div style={{ borderTop: '1px solid #000', paddingTop: 4 }}>
              <span>Net Payable:</span><strong>₹{Number(report.net_amount || 0).toFixed(2)}</strong>
            </div>
            <div><span>Amount Paid ({report.payment_mode}):</span><strong>₹{Number(report.paid_amount || 0).toFixed(2)}</strong></div>
            <div>
              <span>Balance Due:</span>
              <strong>₹{Number(report.due_amount || 0).toFixed(2)}</strong>
            </div>
          </div>

          <div style={{ marginTop: 14, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: 10 }}>
            <BarcodeSvg text={String(report.lab_no || '0')} height={28} barWidth={1.4} />
            <div style={{ fontSize: 11, textAlign: 'right' }}>
              <div>Authorized Signatory</div>
              <div style={{ marginTop: 14, fontWeight: 700 }}>{settings?.technician_name || 'Lab Desk'}</div>
            </div>
          </div>

          {settings?.receipt_footer && (
            <div style={{ textAlign: 'center', fontSize: 11, marginTop: 12, borderTop: '1px dashed #64748b', paddingTop: 6 }}>
              {settings.receipt_footer}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
