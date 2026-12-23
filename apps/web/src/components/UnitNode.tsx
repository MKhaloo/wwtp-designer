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

export default function UnitNode({ data, selected }: NodeProps) {
  const d = data as UnitNodeData;
  const designBits = d.design
    ? Object.entries(d.design)
        .filter(([k]) => !["label_fa", "params_used", "qto_drivers", "stream_out"].includes(k))
        .slice(0, 2)
        .map(([k, v]) => `${k}: ${v}`)
        .join(" · ")
    : "";

  return (
    <div className={`unit-node ${selected ? "selected" : ""} ${d.needs_recalc ? "dirty" : ""}`}>
      <Handle type="target" position={Position.Left} />
      <div className="unit-node-top">
        <div className="unit-icon">
          <UnitIcon type={d.unitType} />
        </div>
        <div>
          <div className="unit-title">{d.labelFa}</div>
          <div className="unit-type">{d.unitType}</div>
        </div>
      </div>
      {d.needs_recalc && <div className="unit-flag">نیاز به محاسبه مجدد</div>}
      {designBits && <div className="unit-design">{designBits}</div>}
      <Handle type="source" position={Position.Right} className="unit-flow-handle" title="خروجی جریان" />
    </div>
  );
}
