import type { Edge, Node, Viewport } from "@xyflow/react";
import { useCallback } from "react";
import { api } from "../api";
import { useDesignGraph } from "../hooks/useDesignGraph";

type Props = {
  projectId: number;
  standardId: string;
  initialNodes: Node[];
  initialEdges: Edge[];
  initialViewport?: Viewport | Record<string, unknown>;
  unitParams?: Record<string, Record<string, unknown>>;
  qtoItems?: { code: string; description: string; quantity: number; unit: string; source_unit: string }[];
  traces?: {
    unit_type?: string;
    formula_id: string;
    name: string;
    equation?: string;
    outputs?: unknown;
    assumptions?: string;
  }[];
  onSaved?: () => void;
  onParamsSaved?: () => void;
};

export function usePlantGraph(props: Props) {
  const catalogLoader = useCallback(() => api.unitCatalog(), []);
  const saveGraph = useCallback(
    (body: { nodes: Node[]; edges: Edge[]; viewport: Viewport | Record<string, unknown> }) =>
      api.saveFlowsheet(props.projectId, body),
    [props.projectId]
  );
  return useDesignGraph({
    projectId: props.projectId,
    standardId: props.standardId,
    initialNodes: props.initialNodes,
    initialEdges: props.initialEdges,
    initialViewport: props.initialViewport,
    unitParams: props.unitParams,
    qtoItems: props.qtoItems,
    traces: props.traces,
    catalogLoader,
    saveGraph,
    onSaved: props.onSaved,
    onParamsSaved: props.onParamsSaved,
    saveLabel: "ذخیره فلو شیت",
  });
}

export default function FlowEditor(props: Props) {
  const panels = usePlantGraph(props);
  return (
    <div className="flow-layout">
      <aside>{panels.palette}</aside>
      <div>{panels.canvas}</div>
      <aside>{panels.inspector}</aside>
    </div>
  );
}
