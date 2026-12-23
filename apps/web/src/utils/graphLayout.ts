import { MarkerType, type Edge, type Node } from "@xyflow/react";

type UnitData = {
  unitType?: string;
  labelFa?: string;
  labelEn?: string;
  design?: Record<string, unknown>;
  needs_recalc?: boolean;
};

export type GraphIssue = {
  id: string;
  severity: "error" | "warning" | "info";
  title: string;
  description: string;
};

export type GraphCheck = {
  issues: GraphIssue[];
  connectedComponents: number;
  isolatedNodes: number;
  errors: number;
  warnings: number;
  infos: number;
};

const SLUDGE_UNITS = new Set(["ras", "thickener", "digester"]);
const RETURN_UNITS = new Set(["ras", "pump"]);

function unitData(node: Node | undefined): UnitData {
  return (node?.data || {}) as UnitData;
}

function unitType(node: Node | undefined): string {
  return unitData(node).unitType || "";
}

function labelOf(node: Node): string {
  const data = unitData(node);
  return data.labelFa || data.labelEn || node.id;
}

function stronglyConnectedComponents(nodes: Node[], edges: Edge[]): string[][] {
  const nodeIds = nodes.map((node) => node.id);
  const adjacency = new Map<string, string[]>(nodeIds.map((id) => [id, []]));
  for (const edge of edges) {
    if (adjacency.has(edge.source) && adjacency.has(edge.target)) {
      adjacency.get(edge.source)!.push(edge.target);
    }
  }

  let nextIndex = 0;
  const indexById = new Map<string, number>();
  const lowById = new Map<string, number>();
  const stack: string[] = [];
  const onStack = new Set<string>();
  const components: string[][] = [];

  function visit(id: string) {
    indexById.set(id, nextIndex);
    lowById.set(id, nextIndex);
    nextIndex += 1;
    stack.push(id);
    onStack.add(id);

    for (const target of adjacency.get(id) || []) {
      if (!indexById.has(target)) {
        visit(target);
        lowById.set(id, Math.min(lowById.get(id)!, lowById.get(target)!));
      } else if (onStack.has(target)) {
        lowById.set(id, Math.min(lowById.get(id)!, indexById.get(target)!));
      }
    }

    if (lowById.get(id) === indexById.get(id)) {
      const component: string[] = [];
      let current = "";
      do {
        current = stack.pop()!;
        onStack.delete(current);
        component.push(current);
      } while (current !== id);
      components.push(component);
    }
  }

  for (const id of nodeIds) {
    if (!indexById.has(id)) visit(id);
  }
  return components;
}

function averagePositionY(component: string[], nodesById: Map<string, Node>): number {
  const values = component
    .map((id) => nodesById.get(id)?.position.y)
    .filter((value): value is number => Number.isFinite(value));
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
}

function nodeHeight(node: Node): number {
  const measured = node.measured?.height;
  if (typeof measured === "number" && measured > 0) return Math.max(96, measured);
  const data = unitData(node);
  return data.design || data.needs_recalc ? 124 : 108;
}

function snap(value: number): number {
  return Math.round(value / 20) * 20;
}

/**
 * A dependency-free layered layout. Strongly connected components are kept
 * together as vertical recycle groups, so intentional loops (e.g. RAS) remain
 * visible instead of being broken or pushed into arbitrary layers.
 */
export function layoutFlowNodes(nodes: Node[], edges: Edge[]): Node[] {
  if (nodes.length === 0) return nodes;

  const nodesById = new Map(nodes.map((node) => [node.id, node]));
  const components = stronglyConnectedComponents(nodes, edges);
  const componentByNode = new Map<string, number>();
  components.forEach((component, componentId) => {
    component.forEach((nodeId) => componentByNode.set(nodeId, componentId));
  });

  const predecessors = new Map<number, Set<number>>();
  const successors = new Map<number, Set<number>>();
  components.forEach((_component, id) => {
    predecessors.set(id, new Set());
    successors.set(id, new Set());
  });

  for (const edge of edges) {
    const source = componentByNode.get(edge.source);
    const target = componentByNode.get(edge.target);
    if (source === undefined || target === undefined || source === target) continue;
    successors.get(source)!.add(target);
    predecessors.get(target)!.add(source);
  }

  const indegree = new Map<number, number>();
  components.forEach((_component, id) => indegree.set(id, predecessors.get(id)!.size));
  const queue = components
    .map((_component, id) => id)
    .filter((id) => indegree.get(id) === 0);
  const topological: number[] = [];
  const layers = new Map<number, number>();
  components.forEach((_component, id) => layers.set(id, 0));

  while (queue.length) {
    const current = queue.shift()!;
    topological.push(current);
    for (const next of successors.get(current) || []) {
      layers.set(next, Math.max(layers.get(next) || 0, (layers.get(current) || 0) + 1));
      indegree.set(next, (indegree.get(next) || 0) - 1);
      if (indegree.get(next) === 0) queue.push(next);
    }
  }

  const layerCount = Math.max(0, ...Array.from(layers.values())) + 1;
  const componentsByLayer = new Map<number, number[]>();
  for (let layer = 0; layer < layerCount; layer += 1) componentsByLayer.set(layer, []);
  for (const componentId of topological) {
    componentsByLayer.get(layers.get(componentId) || 0)!.push(componentId);
  }

  const originalOrder = new Map<number, number>();
  for (const [layer, ids] of componentsByLayer) {
    ids.sort((a, b) => {
      const yDiff = averagePositionY(components[a], nodesById) - averagePositionY(components[b], nodesById);
      return yDiff || a - b;
    });
    ids.forEach((id, index) => originalOrder.set(id, index));
  }

  // Alternating barycenter sweeps reduce crossings while keeping the graph stable.
  for (let pass = 0; pass < 4; pass += 1) {
    for (let layer = 1; layer < layerCount; layer += 1) {
      const ids = componentsByLayer.get(layer)!;
      const previous = new Map(ids.map((id, index) => [id, index]));
      ids.sort((a, b) => {
        const score = (id: number) => {
          const neighbours = Array.from(predecessors.get(id) || []);
          if (!neighbours.length) return originalOrder.get(id) ?? 0;
          return neighbours.reduce((sum, neighbour) => sum + (originalOrder.get(neighbour) ?? 0), 0) / neighbours.length;
        };
        return score(a) - score(b) || (previous.get(a)! - previous.get(b)!);
      });
      ids.forEach((id, index) => originalOrder.set(id, index));
    }

    for (let layer = layerCount - 2; layer >= 0; layer -= 1) {
      const ids = componentsByLayer.get(layer)!;
      const previous = new Map(ids.map((id, index) => [id, index]));
      ids.sort((a, b) => {
        const score = (id: number) => {
          const neighbours = Array.from(successors.get(id) || []);
          if (!neighbours.length) return originalOrder.get(id) ?? 0;
          return neighbours.reduce((sum, neighbour) => sum + (originalOrder.get(neighbour) ?? 0), 0) / neighbours.length;
        };
        return score(a) - score(b) || (previous.get(a)! - previous.get(b)!);
      });
      ids.forEach((id, index) => originalOrder.set(id, index));
    }
  }

  const componentNodeOrder = components.map((component) =>
    [...component].sort((a, b) => {
      const nodeA = nodesById.get(a)!;
      const nodeB = nodesById.get(b)!;
      const yDiff = nodeA.position.y - nodeB.position.y;
      return yDiff || labelOf(nodeA).localeCompare(labelOf(nodeB), "fa");
    }),
  );

  const componentHeight = components.map((component, id) => {
    const ordered = componentNodeOrder[id];
    return ordered.reduce((sum, nodeId) => sum + nodeHeight(nodesById.get(nodeId)!), 0)
      + Math.max(0, ordered.length - 1) * 42;
  });

  const layerHeights = new Map<number, number>();
  for (const [layer, ids] of componentsByLayer) {
    layerHeights.set(
      layer,
      ids.reduce((sum, id) => sum + componentHeight[id], 0) + Math.max(0, ids.length - 1) * 64,
    );
  }
  const tallestLayer = Math.max(0, ...Array.from(layerHeights.values()));
  const positions = new Map<string, { x: number; y: number }>();
  const nodeWidth = 220;
  const columnGap = 116;

  for (let layer = 0; layer < layerCount; layer += 1) {
    const ids = componentsByLayer.get(layer) || [];
    let cursorY = 112 + (tallestLayer - (layerHeights.get(layer) || 0)) / 2;

    for (const componentId of ids) {
      const ordered = componentNodeOrder[componentId];
      for (const nodeId of ordered) {
        const node = nodesById.get(nodeId)!;
        positions.set(nodeId, {
          x: snap(52 + layer * (nodeWidth + columnGap)),
          y: snap(cursorY),
        });
        cursorY += nodeHeight(node) + 42;
      }
      cursorY += 22;
    }
  }

  return nodes.map((node) => {
    const position = positions.get(node.id);
    return position ? { ...node, position } : node;
  });
}

function inferredEdgeLabel(edge: Edge, sourceType: string, targetType: string, isNetwork: boolean): string | undefined {
  if (typeof edge.label === "string" && edge.label.trim()) return edge.label;
  if (isNetwork && (sourceType === "pipe" || targetType === "pipe")) return "جریان ثقلی";
  if (targetType === "ras") return "لجن برگشتی";
  if (sourceType === "ras") return "جریان برگشتی";
  if (targetType === "thickener") return "لجن مازاد";
  if (targetType === "digester") return "لجن تغلیظ‌شده";
  if (targetType === "disinfection") return "پساب زلال";
  return undefined;
}

/** Visual-only edge defaults. The persisted graph is never rewritten by styling. */
export function styleFlowEdges(edges: Edge[], nodes: Node[], isNetwork = false): Edge[] {
  const nodesById = new Map(nodes.map((node) => [node.id, node]));
  return edges.map((edge) => {
    const sourceType = unitType(nodesById.get(edge.source));
    const targetType = unitType(nodesById.get(edge.target));
    const sludge = !isNetwork && (SLUDGE_UNITS.has(sourceType) || SLUDGE_UNITS.has(targetType));
    const color = isNetwork ? "#4384a5" : sludge ? "#b17a35" : "#128b91";
    const label = inferredEdgeLabel(edge, sourceType, targetType, isNetwork);

    return {
      ...edge,
      type: edge.type || "smoothstep",
      animated: edge.animated ?? true,
      markerEnd: edge.markerEnd || { type: MarkerType.ArrowClosed, color },
      style: { ...edge.style, stroke: color, strokeWidth: 2.5 },
      label: label ?? edge.label,
      labelStyle: { ...edge.labelStyle, fill: color, fontSize: 10, fontWeight: 650 },
      labelBgStyle: { ...edge.labelBgStyle, fill: "#ffffff", fillOpacity: 0.96 },
      labelBgPadding: edge.labelBgPadding ?? [6, 3],
      labelBgBorderRadius: edge.labelBgBorderRadius ?? 6,
      interactionWidth: edge.interactionWidth ?? 24,
    };
  });
}

export function inspectFlowGraph(nodes: Node[], edges: Edge[]): GraphCheck {
  const issues: GraphIssue[] = [];
  const nodesById = new Map(nodes.map((node) => [node.id, node]));
  const degree = new Map(nodes.map((node) => [node.id, 0]));
  const undirected = new Map(nodes.map((node) => [node.id, new Set<string>()]));
  const validEdges: Edge[] = [];
  const seenEdges = new Set<string>();

  for (const edge of edges) {
    const sourceExists = nodesById.has(edge.source);
    const targetExists = nodesById.has(edge.target);
    if (!sourceExists || !targetExists) {
      issues.push({
        id: `dangling-${edge.id}`,
        severity: "error",
        title: "اتصال با مبدأ یا مقصد نامعتبر",
        description: `اتصال ${edge.id} به واحدی اشاره می‌کند که در فلوشیت وجود ندارد.`,
      });
      continue;
    }
    if (edge.source === edge.target) {
      issues.push({
        id: `self-${edge.id}`,
        severity: "error",
        title: "اتصال یک واحد به خودش",
        description: `اتصال ${edge.id} یک حلقه خودارجاع ایجاد کرده است.`,
      });
      continue;
    }
    const key = `${edge.source}→${edge.target}`;
    if (seenEdges.has(key)) {
      issues.push({
        id: `duplicate-${edge.id}`,
        severity: "warning",
        title: "اتصال تکراری",
        description: `بین «${labelOf(nodesById.get(edge.source)!)}» و «${labelOf(nodesById.get(edge.target)!)}» بیش از یک اتصال ثبت شده است.`,
      });
      continue;
    }
    seenEdges.add(key);
    validEdges.push(edge);
    degree.set(edge.source, (degree.get(edge.source) || 0) + 1);
    degree.set(edge.target, (degree.get(edge.target) || 0) + 1);
    undirected.get(edge.source)!.add(edge.target);
    undirected.get(edge.target)!.add(edge.source);
  }

  const isolated = nodes.filter((node) => (degree.get(node.id) || 0) === 0);
  if (isolated.length) {
    const names = isolated.slice(0, 4).map(labelOf).join("، ");
    issues.push({
      id: "isolated-nodes",
      severity: "warning",
      title: `${isolated.length.toLocaleString("fa-IR")} واحد بدون اتصال`,
      description: `${names}${isolated.length > 4 ? " و سایر واحدها" : ""} هنوز به مسیر جریان متصل نشده‌اند.`,
    });
  }

  let connectedComponents = 0;
  const visited = new Set<string>();
  for (const node of nodes) {
    if (visited.has(node.id)) continue;
    connectedComponents += 1;
    const stack = [node.id];
    visited.add(node.id);
    while (stack.length) {
      const current = stack.pop()!;
      for (const neighbour of undirected.get(current) || []) {
        if (visited.has(neighbour)) continue;
        visited.add(neighbour);
        stack.push(neighbour);
      }
    }
  }

  if (connectedComponents > 1 && isolated.length === 0) {
    issues.push({
      id: "disconnected-subgraphs",
      severity: "warning",
      title: "چند بخش مستقل شناسایی شد",
      description: `فلوشیت از ${connectedComponents.toLocaleString("fa-IR")} بخش جدا تشکیل شده است؛ پیوستگی مسیرهای فرایندی را بررسی کنید.`,
    });
  }

  const cycles = stronglyConnectedComponents(nodes, validEdges).filter((component) => component.length > 1);
  cycles.forEach((component, index) => {
    const types = component.map((id) => unitType(nodesById.get(id)));
    const hasReturnUnit = types.some((type) => RETURN_UNITS.has(type));
    issues.push({
      id: `cycle-${index}`,
      severity: hasReturnUnit ? "info" : "warning",
      title: hasReturnUnit ? "حلقه بازچرخانی شناسایی شد" : "چرخه در مسیر جریان شناسایی شد",
      description: hasReturnUnit
        ? `حلقه شامل ${component.map((id) => labelOf(nodesById.get(id)!)).join("، ")} است. مسیر برگشت را از نظر عملکرد فرایندی بررسی کنید.`
        : `چرخه شامل ${component.map((id) => labelOf(nodesById.get(id)!)).join("، ")} است؛ از نبود اتصال ناخواسته اطمینان حاصل کنید.`,
    });
  });

  const errors = issues.filter((issue) => issue.severity === "error").length;
  const warnings = issues.filter((issue) => issue.severity === "warning").length;
  const infos = issues.filter((issue) => issue.severity === "info").length;
  return { issues, connectedComponents, isolatedNodes: isolated.length, errors, warnings, infos };
}
