import { useMemo, useState } from "react";
import type { ParamField, UnitSchema } from "../api";
import FormulaBlock from "./FormulaBlock";
import UnitGuidePanel from "./UnitGuidePanel";

const GROUP_FA: Record<string, string> = {
  hydraulic: "هیدرولیک",
  process: "فرایند",
  geometry: "هندسه",
  equipment: "تجهیزات",
  site: "سایت",
};

type Tab = "guide" | "safety" | "inputs" | "results" | "formulas" | "qto";

type Props = {
  schema: UnitSchema | null;
  draft: Record<string, unknown>;
  setDraft: (updater: (d: Record<string, unknown>) => Record<string, unknown>) => void;
  design?: Record<string, unknown> | null;
  relatedQto: { code: string; description: string; quantity: number; unit: string }[];
  relatedTraces: {
    formula_id: string;
    name: string;
    equation?: string;
    outputs?: unknown;
    assumptions?: string;
  }[];
  saving?: boolean;
  readOnly?: boolean;
  onSaveParams?: () => void;
  emptyHint?: string;
};

export default function UnitInspector({
  schema,
  draft,
  setDraft,
  design,
  relatedQto,
  relatedTraces,
  saving,
  readOnly = false,
  onSaveParams,
  emptyHint = "یک واحد را از کانواس انتخاب کنید.",
}: Props) {
  const [tab, setTab] = useState<Tab>("guide");

  const groupedInputs = useMemo(() => {
    if (!schema) return [] as [string, ParamField[]][];
    const map = new Map<string, ParamField[]>();
    for (const f of schema.inputs) {
      const g = f.group || "process";
      if (!map.has(g)) map.set(g, []);
      map.get(g)!.push(f);
    }
    return Array.from(map.entries());
  }, [schema]);

  const invalidInputs = useMemo(() => {
    if (!schema) return [] as string[];
    return schema.inputs.flatMap((field) => {
      if (field.dtype !== "number" && field.dtype !== "integer") return [];
      const value = draft[field.key];
      if (value === undefined || value === null || value === "") return [field.key];
      const numeric = Number(value);
      if (!Number.isFinite(numeric)) return [field.key];
      if (field.dtype === "integer" && !Number.isInteger(numeric)) return [field.key];
      if (field.min !== undefined && numeric < field.min) return [field.key];
      if (field.max !== undefined && numeric > field.max) return [field.key];
      return [];
    });
  }, [schema, draft]);

  if (!schema) {
    return (
      <div className="inspector docked inspector-empty">
        <div className="inspector-empty-card">
          <span className="eyebrow">UNIT INSPECTOR</span>
          <h3>برگه واحد</h3>
          <p className="muted">{emptyHint}</p>
          <div className="inspector-empty-steps">
            <div><b>۱</b><span>یک واحد از پالت سمت راست اضافه کنید.</span></div>
            <div><b>۲</b><span>برای مشاهده راهنما و پارامترها، واحد را انتخاب کنید.</span></div>
            <div><b>۳</b><span>ورودی‌ها را کنترل و سپس طراحی را اجرا کنید.</span></div>
          </div>
        </div>
      </div>
    );
  }

  function renderInput(field: ParamField) {
    const value = draft[field.key] ?? "";
    if (field.dtype === "boolean") {
      return (
        <label key={field.key} className="param-row">
          <span>{field.label_fa}</span>
          <input
            type="checkbox"
            checked={Boolean(value)}
            disabled={readOnly || field.editable === false}
            onChange={(e) => setDraft((d) => ({ ...d, [field.key]: e.target.checked }))}
          />
        </label>
      );
    }
    if (field.dtype === "enum" && field.options) {
      return (
        <label key={field.key} className="param-row">
          <span>
            {field.label_fa} {field.unit && <small>({field.unit})</small>}
          </span>
          <select
            value={String(value)}
            disabled={readOnly || field.editable === false}
            onChange={(e) => setDraft((d) => ({ ...d, [field.key]: e.target.value }))}
          >
            {field.options.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </select>
        </label>
      );
    }
    const numeric = value === "" ? Number.NaN : Number(value);
    const invalid = !Number.isFinite(numeric)
      || (field.dtype === "integer" && !Number.isInteger(numeric))
      || (field.min !== undefined && numeric < field.min)
      || (field.max !== undefined && numeric > field.max);
    return (
      <label key={field.key} className="param-row">
        <span>
          {field.label_fa} {field.unit && <small>({field.unit})</small>}
        </span>
        <input
          type="number"
          min={field.min}
          max={field.max}
          step={field.dtype === "integer" ? 1 : "any"}
          disabled={readOnly || field.editable === false}
          aria-invalid={invalid}
          value={value === undefined || value === null ? "" : String(value)}
          onChange={(e) =>
            setDraft((d) => {
              if (e.target.value === "") {
                const next = { ...d };
                delete next[field.key];
                return next;
              }
              return { ...d, [field.key]: Number(e.target.value) };
            })
          }
        />
        {(field.min !== undefined || field.max !== undefined) && (
          <small className={invalid ? "field-error" : "field-range"}>
            بازه: {field.min ?? "−∞"} تا {field.max ?? "+∞"}{field.description_fa ? ` · ${field.description_fa}` : ""}
          </small>
        )}
      </label>
    );
  }

  const tabs: [Tab, string][] = [
    ["guide", "راهنما"],
    ["safety", "ایمنی"],
    ["inputs", "ورودی"],
    ["results", "نتایج"],
    ["formulas", "فرمول"],
    ["qto", "متره"],
  ];

  return (
    <div className="inspector docked">
      <div className="inspector-head">
        <span className="badge">{schema.maturity}</span>
        <h3 style={{ margin: 0 }}>{schema.label_fa}</h3>
        <span className="muted tiny">
          {schema.label_en} · {schema.unit_type}
        </span>
      </div>

      <div className="tabs dense" role="tablist" aria-label="بخش‌های برگه واحد">
        {tabs.map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={tab === id}
            className={tab === id ? "active" : ""}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "guide" && <UnitGuidePanel guide={schema.guide} mode="intro" />}
      {tab === "safety" && <UnitGuidePanel guide={schema.guide} mode="safety" />}

      {tab === "inputs" && (
        <div className="param-sheet">
          {groupedInputs.map(([group, fields]) => (
            <div key={group}>
              <p className="param-group-title">{GROUP_FA[group] || group}</p>
              {fields.map(renderInput)}
            </div>
          ))}
          {onSaveParams && (
            <button type="button" className="primary" onClick={onSaveParams} disabled={readOnly || saving || invalidInputs.length > 0}>
              ذخیره پارامترها
            </button>
          )}
          {invalidInputs.length > 0 && <p className="field-error">مقادیر خارج از محدوده یا خالی را اصلاح کنید.</p>}
        </div>
      )}

      {tab === "results" && (
        <div className="param-sheet">
          {!design ? (
            <p className="muted">هنوز نتیجه‌ای نیست. طراحی را اجرا کنید.</p>
          ) : (
            <ul className="kv">
              {schema.outputs.map((o) => (
                <li key={o.key}>
                  <span>
                    {o.label_fa} {o.unit && <small>({o.unit})</small>}
                  </span>
                  <strong>{String(design[o.key] ?? "—")}</strong>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {tab === "formulas" && (
        <div className="param-sheet">
          {(schema.guide?.formulas || []).map((f) => (
            <FormulaBlock
              key={f.name_fa + f.equation}
              name={f.name_fa}
              equation={f.equation}
              meaning={f.meaning_fa}
              variables={f.variables_fa}
            />
          ))}
          <p className="param-group-title">ردپای اجرا</p>
          {relatedTraces.length === 0 ? (
            <p className="muted">پس از طراحی، فرمول‌های محاسبه‌شده اینجا می‌آیند.</p>
          ) : (
            relatedTraces.map((t) => (
              <FormulaBlock
                key={t.formula_id}
                name={t.name}
                equation={t.equation || "—"}
                meaning={typeof t.outputs === "object" ? JSON.stringify(t.outputs) : String(t.outputs ?? "")}
                variables={t.assumptions}
                meta={t.formula_id}
              />
            ))
          )}
        </div>
      )}

      {tab === "qto" && (
        <div className="param-sheet">
          {relatedQto.length === 0 ? (
            <p className="muted">ردیف متره‌ای برای این واحد نیست.</p>
          ) : (
            <ul className="kv">
              {relatedQto.map((i) => (
                <li key={i.code}>
                  <span>{i.description}</span>
                  <strong>
                    {i.quantity} {i.unit}
                  </strong>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
