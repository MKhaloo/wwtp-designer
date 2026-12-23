
import type { DesignRun } from "../api";

type Mode = "wwtp" | "network";
type RecordValue = Record<string, unknown>;

type Props = {
  mode: Mode;
  design: DesignRun;
  onClose: () => void;
};

function record(value: unknown): RecordValue {
  return value && typeof value === "object" && !Array.isArray(value)
    ? value as RecordValue
    : {};
}

function list(value: unknown): RecordValue[] {
  return Array.isArray(value) ? value.map(record) : [];
}

function number(value: unknown, digits = 2): string {
  if (value === null || value === undefined || value === "") return "—";
  const parsed = Number(value);
  return Number.isFinite(parsed)
    ? parsed.toLocaleString("fa-IR", { maximumFractionDigits: digits, minimumFractionDigits: 0 })
    : "—";
}

function percent(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  const parsed = Number(value);
  return Number.isFinite(parsed) ? number(parsed, 1) + "٪" : "—";
}

function hydraulicStatusLabel(value: unknown): string {
  switch (String(value || "")) {
    case "ok": return "جریان آزاد";
    case "warning": return "نیازمند بررسی";
    case "surcharge": return "احتمال جریان تحت فشار";
    case "no_flow": return "بدون جریان";
    default: return "نامعتبر";
  }
}

function Metric({ label, value, unit, tone = "" }: { label: string; value: string; unit?: string; tone?: string }) {
  return (
    <div className={"engineering-metric " + tone}>
      <span>{label}</span>
      <strong>{value}{unit ? <small>{unit}</small> : null}</strong>
    </div>
  );
}

function HydraulicProfile({ mass }: { mass: RecordValue }) {
  const profile = record(mass.hydraulic_profile);
  const segments = list(profile.segments);
  const flowBalance = list(profile.flow_balance);
  const warnings = Array.isArray(profile.warnings) ? profile.warnings.map(String) : [];
  const limitations = Array.isArray(profile.limitations) ? profile.limitations.map(String) : [];
  const statusLabel = String(profile.status || "partial");

  return (
    <>
      <div className="engineering-summary-grid">
        <Metric label="تعداد لوله‌ها" value={number(profile.pipe_count, 0)} />
        <Metric label="طول کل مسیر" value={number(profile.total_length_m)} unit="m" />
        <Metric label="حداکثر پرشدگی" value={percent(profile.max_fill_ratio === null || profile.max_fill_ratio === undefined ? null : Number(profile.max_fill_ratio) * 100)} tone={profile.max_fill_ratio !== null && profile.max_fill_ratio !== undefined && Number(profile.max_fill_ratio) > 0.8 ? "metric-warning" : ""} />
        <Metric label="حداقل سرعت" value={number(profile.min_velocity_mps)} unit="m/s" tone={profile.min_velocity_mps !== null && profile.min_velocity_mps !== undefined && Number(profile.min_velocity_mps) < 0.6 ? "metric-warning" : ""} />
        <Metric label="تعداد هشدارها" value={number(profile.warning_count, 0)} tone={warnings.length ? "metric-warning" : "metric-good"} />
      </div>

      <div className="engineering-section-heading">
        <div>
          <h3>جدول پروفیل طولی لوله‌ها</h3>
          <p>حل عمق جریان با رابطه مانینگ و هندسه دقیق مقطع دایره‌ای</p>
        </div>
        <span className="engineering-status">{statusLabel === "partial" ? "تحلیل مقدماتی" : statusLabel}</span>
      </div>

      {segments.length ? (
        <div className="engineering-table-wrap">
          <table className="engineering-table">
            <thead>
              <tr>
                <th>لوله / مسیر</th>
                <th>طول (m)</th>
                <th>DN (mm)</th>
                <th>دبی (L/s)</th>
                <th>شیب</th>
                <th>سرعت (m/s)</th>
                <th>عمق (m)</th>
                <th>پرشدگی</th>
                <th>وضعیت هیدرولیکی</th>
                <th>کف ابتدا / انتها (m)</th>
                <th>سطح آب ابتدا (m)</th>
                <th>سطح آب انتها (m)</th>
              </tr>
            </thead>
            <tbody>
              {segments.map((item) => (
                <tr key={String(item.node_id)}>
                  <td>
                    <strong>{String(item.label || item.node_id)}</strong>
                    <small>{String(item.upstream_label || "—")} ← {String(item.downstream_label || "—")}</small>
                  </td>
                  <td>{number(item.length_m)}</td>
                  <td>{number(item.diameter_mm, 0)}</td>
                  <td>{number(item.design_flow_lps)}</td>
                  <td>{number(Number(item.slope) * 1000, 2)}‰</td>
                  <td>{number(item.velocity_mps)}</td>
                  <td>{number(item.depth_m)}</td>
                  <td>
                    <span className={"engineering-value-tag " + (Number(item.fill_ratio) > 0.8 ? "warning" : "")}>
                      {percent(item.fill_ratio === null || item.fill_ratio === undefined ? null : Number(item.fill_ratio) * 100)}
                    </span>
                  </td>
                  <td><span className={"engineering-value-tag " + (item.hydraulic_status === "surcharge" || item.hydraulic_status === "warning" ? "warning" : "good")}>{hydraulicStatusLabel(item.hydraulic_status)}</span></td>
                  <td>{number(item.upstream_invert_m)} / {number(item.downstream_invert_m)}</td>
                  <td>{number(item.water_level_start_m)}</td>
                  <td>{number(item.water_level_end_m)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="engineering-empty">در گراف فعلی لوله‌ای برای تحلیل هیدرولیکی وجود ندارد.</div>
      )}

      {flowBalance.length > 0 && (
        <>
          <div className="engineering-section-heading">
            <div>
              <h3>کنترل پیوستگی دبی در گره‌ها</h3>
              <p>مقایسه دبی ورودی، جریان جانبی و خروجی در منهول‌ها و نقاط تحویل</p>
            </div>
          </div>
          <div className="engineering-table-wrap">
            <table className="engineering-table compact">
              <thead>
                <tr>
                  <th>گره</th>
                  <th>ورودی (L/s)</th>
                  <th>ورودی جانبی (L/s)</th>
                  <th>خروجی (L/s)</th>
                  <th>باقیمانده (L/s)</th>
                  <th>وضعیت</th>
                </tr>
              </thead>
              <tbody>
                {flowBalance.map((item) => (
                  <tr key={String(item.node_id)}>
                    <td><strong>{String(item.label || item.node_id)}</strong></td>
                    <td>{number(item.incoming_lps)}</td>
                    <td>{number(item.lateral_inflow_lps)}</td>
                    <td>{number(item.outgoing_lps)}</td>
                    <td>{number(item.residual_lps)}</td>
                    <td><span className={"engineering-value-tag " + (item.status === "warning" ? "warning" : "good")}>{item.status === "warning" ? "نیازمند بررسی" : "سازگار"}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {warnings.length > 0 && (
        <div className="engineering-alert-list">
          <strong>موارد نیازمند بررسی</strong>
          {warnings.map((warning, index) => <p key={String(index) + "-" + warning}>{warning}</p>)}
        </div>
      )}

      {limitations.length > 0 && (
        <details className="engineering-limitations">
          <summary>دامنه و محدودیت‌های مدل</summary>
          <ul>{limitations.map((item) => <li key={item}>{item}</li>)}</ul>
        </details>
      )}
      <p className="engineering-footnote">
        پروفیل ارائه‌شده تحلیل پایدار جریان آزاد است؛ برای طراحی نهایی باید برداشت نقشه‌برداری، تراز پذیرنده، افت‌های موضعی، شرایط پایین‌دست و کنترل مهندس مسئول اعمال شوند.
      </p>
    </>
  );
}

function PollutantBalance({ mass }: { mass: RecordValue }) {
  const loads = list(mass.pollutant_loads);
  return (
    <>
      <div className="engineering-summary-grid">
        <Metric label="دبی متوسط" value={number(mass.flow_m3_d)} unit="m³/d" />
        <Metric label="دبی پیک" value={number(mass.flow_peak_m3_d)} unit="m³/d" />
        <Metric label="تعداد آلاینده‌های مدل‌شده" value={number(loads.length, 0)} />
        <Metric label="وضعیت موازنه" value="جزئی" tone="metric-warning" />
      </div>
      <div className="engineering-section-heading">
        <div>
          <h3>مقایسه بار جرمی ورودی و خروجی</h3>
          <p>بار جرمی بر اساس دبی متوسط و غلظت‌های مدل‌شده محاسبه شده است.</p>
        </div>
      </div>
      {loads.length ? (
        <div className="engineering-table-wrap">
          <table className="engineering-table compact">
            <thead>
              <tr>
                <th>پارامتر</th>
                <th>ورودی (mg/L)</th>
                <th>خروجی (mg/L)</th>
                <th>بار ورودی (kg/d)</th>
                <th>بار خروجی (kg/d)</th>
                <th>حذف (kg/d)</th>
                <th>راندمان حذف</th>
              </tr>
            </thead>
            <tbody>
              {loads.map((item) => (
                <tr key={String(item.parameter)}>
                  <td><strong>{String(item.label_fa || item.parameter)}</strong></td>
                  <td>{number(item.influent_mg_l)}</td>
                  <td>{number(item.effluent_mg_l)}</td>
                  <td>{number(item.influent_kg_d)}</td>
                  <td>{number(item.effluent_kg_d)}</td>
                  <td>{number(item.removed_kg_d)}</td>
                  <td><span className="engineering-value-tag good">{percent(item.removal_percent)}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="engineering-empty">پس از اجرای طراحی، بار جرمی آلاینده‌ها در این بخش نمایش داده می‌شود.</div>
      )}
      <div className="engineering-alert-list">
        <strong>محدوده اعتبار</strong>
        <p>{String(mass.coverage_note || "این گزارش، موازنه کامل جرم و جریان‌های داخلی را ارائه نمی‌کند.")}</p>
      </div>
      <p className="engineering-footnote">
        این جدول موازنه کامل جرم تصفیه‌خانه نیست. برای بستن موازنه باید جریان‌های برگشتی، تولید و دفع لجن، مواد مغذی، گاز و جریان‌های جانبی نیز با داده‌های معتبر مدل شوند.
      </p>
    </>
  );
}

export default function EngineeringAnalysisPanel({ mode, design, onClose }: Props) {
  const mass = record(design.mass_balance);
  const isNetwork = mode === "network";

  return (
    <div className="engineering-analysis-backdrop" role="presentation" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="engineering-analysis-panel" role="dialog" aria-modal="true" aria-labelledby="engineering-analysis-title">
        <header className="engineering-analysis-header">
          <div>
            <span className="engineering-kicker">ENGINEERING ANALYSIS · RUN #{design.id}</span>
            <h2 id="engineering-analysis-title">{isNetwork ? "پروفیل هیدرولیکی شبکه" : "تحلیل بار جرمی تصفیه‌خانه"}</h2>
            <p>{isNetwork ? "نتایج محاسبات لوله‌ها، تراز کف و کنترل پیوستگی دبی" : "مقایسه بار آلاینده‌های ورودی و خروجی بر مبنای اجرای طراحی"}</p>
          </div>
          <button type="button" className="engineering-close" onClick={onClose} aria-label="بستن تحلیل">×</button>
        </header>
        <div className="engineering-analysis-body">
          {isNetwork ? <HydraulicProfile mass={mass} /> : <PollutantBalance mass={mass} />}
        </div>
        <footer className="engineering-analysis-footer">
          <span>وضعیت اجرای طراحی: {design.status === "partial" ? "مقدماتی / نیازمند کنترل مهندسی" : design.status === "ok" ? "موفق" : design.status}</span>
          <button type="button" onClick={onClose}>بستن گزارش</button>
        </footer>
      </section>
    </div>
  );
}
