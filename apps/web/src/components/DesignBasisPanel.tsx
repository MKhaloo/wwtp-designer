import { FormEvent, useMemo, useState } from "react";
import type { Project, ReferenceMetadata } from "../api";

type Props = {
  project: Project;
  standardLabel?: string;
  standardMaturity?: string;
  standardReference?: ReferenceMetadata | null;
  onClose: () => void;
  onSave: (values: Partial<Project>) => Promise<unknown>;
};

type NumericField = {
  key: keyof Project;
  label: string;
  unit: string;
  min: number;
  max: number;
  step?: number;
  optional?: boolean;
};

const GROUPS: { title: string; hint: string; fields: NumericField[] }[] = [
  {
    title: "دبی و شرایط سایت",
    hint: "مبنای هیدرولیکی و شرایطی که روی ظرفیت و انتقال جرم اثر می‌گذارد.",
    fields: [
      { key: "capacity_m3_d", label: "دبی متوسط روزانه", unit: "m³/d", min: 1, max: 10_000_000 },
      { key: "peak_factor", label: "ضریب پیک", unit: "—", min: 1, max: 10, step: 0.05 },
      { key: "q_min_factor", label: "ضریب حداقل دبی", unit: "—", min: 0.01, max: 1, step: 0.01 },
      { key: "temperature_c", label: "دمای مبنا", unit: "°C", min: 0, max: 45, step: 0.5 },
      { key: "temperature_winter_c", label: "دمای زمستان", unit: "°C", min: 0, max: 45, step: 0.5, optional: true },
      { key: "temperature_summer_c", label: "دمای تابستان", unit: "°C", min: 0, max: 50, step: 0.5, optional: true },
      { key: "elevation_m", label: "ارتفاع از سطح دریا", unit: "m", min: -500, max: 6000, step: 1 },
    ],
  },
  {
    title: "مشخصات فاضلاب ورودی",
    hint: "غلظت‌های طراحی باید از نمونه‌برداری معتبر یا مبنای مصوب پروژه بیایند.",
    fields: [
      { key: "bod_mg_l", label: "BOD₅", unit: "mg/L", min: 0, max: 5000 },
      { key: "cod_mg_l", label: "COD", unit: "mg/L", min: 0, max: 15_000 },
      { key: "tss_mg_l", label: "TSS", unit: "mg/L", min: 0, max: 10_000 },
      { key: "vss_mg_l", label: "VSS", unit: "mg/L", min: 0, max: 10_000, optional: true },
      { key: "tn_mg_l", label: "نیتروژن کل", unit: "mg/L", min: 0, max: 2000 },
      { key: "nh4_mg_l", label: "آمونیاک", unit: "mg/L", min: 0, max: 2000, optional: true },
      { key: "tp_mg_l", label: "فسفر کل", unit: "mg/L", min: 0, max: 1000 },
      { key: "alkalinity_mg_l", label: "قلیائیت به صورت CaCO₃", unit: "mg/L", min: 0, max: 10_000, optional: true },
    ],
  },
  {
    title: "اهداف کیفیت پساب",
    hint: "این مقادیر هدف طراحی‌اند؛ انطباق قانونی باید در گزارش مبنای طرح ثبت شود.",
    fields: [
      { key: "effluent_bod_mg_l", label: "BOD₅ خروجی", unit: "mg/L", min: 0, max: 1000 },
      { key: "effluent_tss_mg_l", label: "TSS خروجی", unit: "mg/L", min: 0, max: 1000 },
      { key: "effluent_tn_mg_l", label: "TN خروجی", unit: "mg/L", min: 0, max: 500, optional: true },
      { key: "effluent_nh4_mg_l", label: "NH₄ خروجی", unit: "mg/L", min: 0, max: 500, optional: true },
      { key: "effluent_tp_mg_l", label: "TP خروجی", unit: "mg/L", min: 0, max: 200, optional: true },
    ],
  },
];

function asNumber(value: unknown): number | undefined {
  return typeof value === "number" && Number.isFinite(value) ? value : undefined;
}

export default function DesignBasisPanel({
  project,
  standardLabel,
  standardMaturity,
  standardReference,
  onClose,
  onSave,
}: Props) {
  const [draft, setDraft] = useState<Partial<Project>>({ ...project });
  const [saving, setSaving] = useState(false);
  const [serverError, setServerError] = useState("");

  const errors = useMemo(() => {
    const next: Record<string, string> = {};
    if (!String(draft.name || "").trim()) next.name = "نام پروژه الزامی است.";
    for (const group of GROUPS) {
      for (const field of group.fields) {
        const value = asNumber(draft[field.key]);
        if (value === undefined) {
          if (!field.optional) next[String(field.key)] = "این مقدار الزامی است.";
          continue;
        }
        if (value < field.min || value > field.max) {
          next[String(field.key)] = `بازه مجاز ${field.min.toLocaleString("fa-IR")} تا ${field.max.toLocaleString("fa-IR")}`;
        }
      }
    }
    if (
      asNumber(draft.cod_mg_l) !== undefined &&
      asNumber(draft.bod_mg_l) !== undefined &&
      Number(draft.cod_mg_l) < Number(draft.bod_mg_l)
    ) {
      next.cod_mg_l = "COD نباید کمتر از BOD باشد.";
    }
    return next;
  }, [draft]);

  const bodLoad = (Number(draft.capacity_m3_d || 0) * Number(draft.bod_mg_l || 0)) / 1000;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (Object.keys(errors).length) return;
    setSaving(true);
    setServerError("");
    try {
      const payload = { ...draft, name: String(draft.name).trim() };
      delete payload.id;
      delete payload.owner_id;
      delete payload.created_at;
      delete payload.updated_at;
      await onSave(payload);
      onClose();
    } catch (error) {
      setServerError((error as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="basis-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="basis-panel" role="dialog" aria-modal="true" aria-labelledby="basis-title">
        <header className="basis-head">
          <div>
            <span className="eyebrow">Design Basis</span>
            <h2 id="basis-title">مبنای طراحی پروژه</h2>
            <p>ورودی‌های هیدرولیکی، کیفی و اهداف خروجی که همه محاسبات باید به آن‌ها قابل ردیابی باشند.</p>
          </div>
          <button type="button" className="ghost-btn" onClick={onClose} aria-label="بستن پنل مبنای طراحی">✕</button>
        </header>

        <div className="basis-summary">
          <div><span>مرجع فعال</span><strong>{standardLabel || project.standard_id}</strong></div>
          <div><span>بلوغ محاسبات</span><strong className={`maturity maturity-${standardMaturity || "partial"}`}>{standardMaturity === "ready" ? "آماده مهندسی" : standardMaturity === "placeholder" ? "در حال توسعه" : "نیازمند کنترل"}</strong></div>
          <div><span>ویرایش مرجع</span><strong>{standardReference?.edition || "ثبت نشده"}</strong></div>
          <div><span>بار BOD ورودی</span><strong>{bodLoad.toLocaleString("fa-IR", { maximumFractionDigits: 1 })} kg/d</strong></div>
        </div>

        {standardReference && (
          <aside className="reference-disclaimer">
            <div>
              <b>{standardReference.title_fa}</b>
              <span>{standardReference.publisher} · {standardReference.year}</span>
            </div>
            <p>{standardReference.notes_fa}</p>
            <div className="reference-tags">
              <span>پیاده‌سازی: {standardReference.implementation_status}</span>
              <span>راستی‌آزمایی: {standardReference.verification_status}</span>
              {standardReference.source_url && <a href={standardReference.source_url} target="_blank" rel="noreferrer">مشاهده منبع ↗</a>}
            </div>
          </aside>
        )}

        <form onSubmit={submit} className="basis-form" noValidate>
          <div className="basis-project-meta">
            <label>
              نام پروژه
              <input value={draft.name || ""} onChange={(e) => setDraft((d) => ({ ...d, name: e.target.value }))} aria-invalid={Boolean(errors.name)} />
              {errors.name && <small className="field-error">{errors.name}</small>}
            </label>
            <label>
              توضیح و مبنای داده
              <textarea value={draft.description || ""} rows={2} onChange={(e) => setDraft((d) => ({ ...d, description: e.target.value }))} placeholder="منبع آمار جمعیت، دوره نمونه‌برداری، افق طرح و محدودیت‌های پروژه…" />
            </label>
          </div>

          {GROUPS.map((group) => (
            <fieldset key={group.title} className="basis-group">
              <legend>{group.title}</legend>
              <p>{group.hint}</p>
              <div className="basis-grid">
                {group.fields.map((field) => {
                  const error = errors[String(field.key)];
                  const current = draft[field.key];
                  return (
                    <label key={String(field.key)}>
                      <span>{field.label} <small>{field.unit}</small>{field.optional && <em>اختیاری</em>}</span>
                      <input
                        type="number"
                        min={field.min}
                        max={field.max}
                        step={field.step || "any"}
                        value={typeof current === "number" ? current : ""}
                        aria-invalid={Boolean(error)}
                        onChange={(e) => {
                          const value = e.target.value === "" ? null : Number(e.target.value);
                          setDraft((d) => ({ ...d, [field.key]: value }));
                        }}
                      />
                      {error && <small className="field-error">{error}</small>}
                    </label>
                  );
                })}
              </div>
            </fieldset>
          ))}

          {serverError && <div className="operation-message error" role="alert">{serverError}</div>}
          {Object.keys(errors).length > 0 && <p className="basis-validation-note">پیش از ذخیره، مقادیر مشخص‌شده را اصلاح کنید.</p>}
          <footer className="basis-actions">
            <button type="button" onClick={onClose}>انصراف</button>
            <button type="submit" className="primary" disabled={saving || Object.keys(errors).length > 0}>
              {saving ? "در حال ذخیره…" : "ثبت مبنای طراحی"}
            </button>
          </footer>
        </form>
      </section>
    </div>
  );
}
