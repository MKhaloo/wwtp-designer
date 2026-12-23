import { Handle, Position, type NodeProps } from "@xyflow/react";
import { UnitIcon } from "./unitIcons";

export type UnitNodeData = {
  unitType: string;
  labelFa: string;
  labelEn?: string;
  design?: Record<string, unknown>;
  params?: Record<string, unknown>;
  qto_drivers?: Record<string, number>;
  needs_recalc?: boolean;
};

const UNIT_STAGE: Record<string, { label: string; className: string }> = {
  screen: { label: "پیش‌تصفیه", className: "stage-headworks" },
  grit: { label: "پیش‌تصفیه", className: "stage-headworks" },
  primary_clarifier: { label: "ته‌نشینی اولیه", className: "stage-primary" },
  aeration: { label: "تصفیه زیستی", className: "stage-biological" },
  secondary_clarifier: { label: "زلال‌سازی", className: "stage-clarification" },
  disinfection: { label: "تصفیه تکمیلی", className: "stage-tertiary" },
  ras: { label: "خط لجن", className: "stage-sludge" },
  thickener: { label: "خط لجن", className: "stage-sludge" },
  digester: { label: "خط لجن", className: "stage-sludge" },
  pump: { label: "انتقال", className: "stage-transfer" },
  splitter: { label: "توزیع جریان", className: "stage-transfer" },
  combiner: { label: "تجمیع جریان", className: "stage-transfer" },
  manhole: { label: "شبکه", className: "stage-network" },
  pipe: { label: "شبکه", className: "stage-network" },
  outfall: { label: "شبکه", className: "stage-network" },
  lift_station: { label: "شبکه", className: "stage-network" },
};

export default function UnitNode({ data, selected }: NodeProps) {
  const d = data as UnitNodeData;
  const stage = UNIT_STAGE[d.unitType] || { label: "واحد فرایندی", className: "stage-other" };
  const designBits = d.design
    ? Object.entries(d.design)
        .filter(([k]) => !["label_fa", "params_used", "qto_drivers", "stream_out"].includes(k))
        .slice(0, 2)
        .map(([k, v]) => `${k}: ${v}`)
        .join(" · ")
    : "";

  return (
    <div className={`unit-node ${stage.className} ${selected ? "selected" : ""} ${d.needs_recalc ? "dirty" : ""}`}>
      <Handle type="target" position={Position.Left} className="unit-flow-handle" title="ورودی جریان" />
      <div className="unit-node-top">
        <div className="unit-icon">
          <UnitIcon type={d.unitType} />
        </div>
        <div className="unit-node-copy">
          <div className="unit-title">{d.labelFa}</div>
          <div className="unit-type">{d.unitType}</div>
        </div>
        <span className="unit-stage-pill">{stage.label}</span>
      </div>
      {d.needs_recalc && <div className="unit-flag">نیاز به محاسبه مجدد</div>}
      {designBits && <div className="unit-design">{designBits}</div>}
      <Handle type="source" position={Position.Right} className="unit-flow-handle" title="خروجی جریان" />
    </div>
  );
}
