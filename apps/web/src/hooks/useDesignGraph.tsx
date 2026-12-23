import {
  Background,
  ConnectionLineType,
  Controls,
  MiniMap,
  ReactFlow,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type EdgeChange,
  type Node,
  type NodeChange,
  type OnSelectionChangeParams,
  type ReactFlowInstance,
  type Viewport,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, type UnitCatalogItem, type UnitSchema } from "../api";
import UnitInspector from "../components/UnitInspector";
import UnitNode, { type UnitNodeData } from "../components/UnitNode";
import { inspectFlowGraph, layoutFlowNodes, styleFlowEdges } from "../utils/graphLayout";

const nodeTypes = { unitNode: UnitNode };

type Trace = {
  unit_type?: string;
  formula_id: string;
  name: string;
  equation?: string;
  outputs?: unknown;
  assumptions?: string;
};

type QtoItem = {
  code: string;
  description: string;
  quantity: number;
  unit: string;
  source_unit: string;
};

export type DesignGraphOptions = {
  projectId: number;
  standardId: string;
  initialNodes: Node[];
  initialEdges: Edge[];
  initialViewport?: Viewport | Record<string, unknown>;
  unitParams?: Record<string, Record<string, unknown>>;
  qtoItems?: QtoItem[];
  traces?: Trace[];
  catalogLoader: () => Promise<UnitCatalogItem[]>;
  saveGraph: (body: { nodes: Node[]; edges: Edge[]; viewport: Viewport | Record<string, unknown> }) => Promise<unknown>;
  onSaved?: () => void;
  onParamsSaved?: () => void;
  saveLabel?: string;
  readOnly?: boolean;
};

export type DesignGraphPanels = {
  palette: ReactNode;
  canvas: ReactNode;
  inspector: ReactNode;
  message: string;
  dirty: boolean;
};

function normalizeViewport(value?: Viewport | Record<string, unknown>): Viewport {
  const x = Number(value?.x);
  const y = Number(value?.y);
  const zoom = Number(value?.zoom);
  return {
    x: Number.isFinite(x) ? x : 0,
    y: Number.isFinite(y) ? y : 0,
    zoom: Number.isFinite(zoom) && zoom > 0 ? zoom : 0.85,
  };
}

function hasStoredViewport(value?: Viewport | Record<string, unknown>): boolean {
  return [value?.x, value?.y, value?.zoom].every((item) => Number.isFinite(Number(item)));
}

export function useDesignGraph(opts: DesignGraphOptions): DesignGraphPanels {
  const {
    projectId,
    standardId,
    initialNodes,
    initialEdges,
    initialViewport,
    unitParams,
    qtoItems = [],
    traces = [],
    catalogLoader,
    saveGraph,
    onSaved,
    onParamsSaved,
    saveLabel = "ذخیره گراف",
    readOnly = false,
  } = opts;

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [catalog, setCatalog] = useState<UnitCatalogItem[]>([]);
  const [catalogSearch, setCatalogSearch] = useState("");
  const [showDiagnostics, setShowDiagnostics] = useState(false);
  const [selected, setSelected] = useState<Node | null>(null);
  const [schema, setSchema] = useState<UnitSchema | null>(null);
  const [draft, setDraft] = useState<Record<string, unknown>>({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [dirty, setDirty] = useState(false);
  const [viewport, setViewport] = useState<Viewport>(() => normalizeViewport(initialViewport));
  const [flowInstance, setFlowInstance] = useState<ReactFlowInstance | null>(null);
  const hydrated = useRef(false);
  const dirtyRef = useRef(false);
  const revisionRef = useRef(0);
  const savingRef = useRef(false);
  const latestGraphRef = useRef({ nodes, edges, viewport });
  const incomingRevision = useMemo(
    () => JSON.stringify({ nodes: initialNodes, edges: initialEdges, viewport: initialViewport || {} }),
    [initialNodes, initialEdges, initialViewport]
  );

  useEffect(() => {
    dirtyRef.current = dirty;
  }, [dirty]);

  useEffect(() => {
    latestGraphRef.current = { nodes, edges, viewport };
  }, [nodes, edges, viewport]);

  const markDirty = useCallback(() => {
    revisionRef.current += 1;
    dirtyRef.current = true;
    setDirty(true);
  }, []);

  const persistGraph = useCallback(async (source: "auto" | "manual" = "manual") => {
    if (readOnly || savingRef.current) return;
    savingRef.current = true;
    const savedRevision = revisionRef.current;
    const snapshot = latestGraphRef.current;
    setSaving(true);
    setMessage(source === "auto" ? "در حال ذخیره خودکار…" : "");
    try {
      await saveGraph({
        nodes: snapshot.nodes,
        edges: snapshot.edges,
        viewport: flowInstance?.getViewport() || snapshot.viewport,
      });
      if (revisionRef.current === savedRevision) {
        dirtyRef.current = false;
        setDirty(false);
        setMessage(source === "auto" ? "آخرین تغییرات به‌صورت خودکار ذخیره شد." : "گراف و نمای فعلی ذخیره شد.");
      } else {
        setMessage("تغییر تازه‌ای ثبت شده؛ ذخیره خودکار ادامه پیدا می‌کند.");
      }
      onSaved?.();
    } catch (error) {
      setMessage(`ذخیره انجام نشد: ${(error as Error).message}`);
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  }, [saveGraph, flowInstance, onSaved, readOnly]);

  useEffect(() => {
    if (readOnly || !dirty || !hydrated.current || saving) return;
    const timer = window.setTimeout(() => {
      void persistGraph("auto");
    }, 1400);
    return () => window.clearTimeout(timer);
  }, [dirty, nodes, edges, viewport, saving, persistGraph, readOnly]);

  useEffect(() => {
    let active = true;
    catalogLoader()
      .then((items) => active && setCatalog(items))
      .catch((error) => active && setMessage(`خطا در بارگذاری کاتالوگ: ${(error as Error).message}`));
    return () => {
      active = false;
    };
  }, [catalogLoader]);

  useEffect(() => {
    if (hydrated.current && dirtyRef.current) {
      setMessage("نسخهٔ جدیدی از سرور دریافت شد؛ برای جلوگیری از حذف تغییرات محلی، روی پیش‌نویس اعمال نشد.");
      return;
    }
    hydrated.current = true;
    setNodes(initialNodes);
    setEdges(initialEdges);
    const nextViewport = normalizeViewport(initialViewport);
    setViewport(nextViewport);
    flowInstance?.setViewport(nextViewport, { duration: 0 });
    setSelected((current) => current ? initialNodes.find((node) => node.id === current.id) || null : null);
  }, [incomingRevision, flowInstance, setNodes, setEdges]);

  const selectedType = (selected?.data as UnitNodeData | undefined)?.unitType;

  const filteredCatalog = useMemo(() => {
    const query = catalogSearch.trim().toLocaleLowerCase();
    if (!query) return catalog;
    return catalog.filter((item) =>
      [item.labelFa, item.labelEn, item.unitType]
        .filter(Boolean)
        .some((value) => value.toLocaleLowerCase().includes(query)),
    );
  }, [catalog, catalogSearch]);

  const isNetwork = standardId === "network_gravity";
  const graphCheck = useMemo(() => inspectFlowGraph(nodes, edges), [nodes, edges]);
  const renderedEdges = useMemo(
    () => styleFlowEdges(edges, nodes, isNetwork),
    [edges, nodes, isNetwork],
  );

  const handleFitView = useCallback(() => {
    if (!flowInstance) return;
    void flowInstance.fitView({ padding: 0.2, duration: 420 }).then(() => {
      setViewport(flowInstance.getViewport());
    });
  }, [flowInstance]);

  const handleAutoLayout = useCallback(() => {
    if (readOnly || nodes.length === 0) return;
    setNodes(layoutFlowNodes(nodes, edges));
    markDirty();
    setMessage("چیدمان خودکار اعمال شد؛ حلقه‌های بازچرخانی حفظ شده‌اند.");
    window.requestAnimationFrame(() => {
      if (!flowInstance) return;
      void flowInstance.fitView({ padding: 0.2, duration: 480 }).then(() => {
        setViewport(flowInstance.getViewport());
      });
    });
  }, [nodes, edges, readOnly, setNodes, markDirty, flowInstance]);

  useEffect(() => {
    if (!selectedType) {
      setSchema(null);
      return;
    }
    let active = true;
    setMessage("");
    api
      .unitSchema(standardId, selectedType)
      .then((s) => {
        if (!active) return;
        setSchema(s);
        const fromProject = unitParams?.[selectedType] || {};
        const fromNode = ((selected?.data as UnitNodeData).params as Record<string, unknown>) || {};
        const defaults = Object.fromEntries(s.inputs.map((f) => [f.key, f.default]));
        setDraft({ ...defaults, ...fromProject, ...fromNode });
      })
      .catch((e) => active && setMessage(String(e.message || e)));
    return () => {
      active = false;
    };
  }, [selectedType, standardId, unitParams, selected]);

  const onConnect = useCallback(
    (connection: Connection) => {
      if (readOnly) return;
      markDirty();
      setEdges((eds) => addEdge(connection, eds));
    },
    [markDirty, setEdges, readOnly]
  );

  const handleNodesChange = useCallback(
    (changes: NodeChange[]) => {
      if (!readOnly && changes.some((change) => change.type !== "select" && change.type !== "dimensions")) markDirty();
      onNodesChange(changes);
    },
    [markDirty, onNodesChange, readOnly]
  );

  const handleEdgesChange = useCallback(
    (changes: EdgeChange[]) => {
      if (!readOnly && changes.some((change) => change.type !== "select")) markDirty();
      onEdgesChange(changes);
    },
    [markDirty, onEdgesChange, readOnly]
  );

  const onSelectionChange = useCallback(({ nodes: sel }: OnSelectionChangeParams) => {
    setSelected(sel[0] ?? null);
  }, []);

  function addUnit(item: UnitCatalogItem) {
    if (readOnly) return;
    const id = `${item.unitType}_${Date.now()}`;
    const rightmost = nodes.length ? Math.max(...nodes.map((node) => node.position.x)) : 52;
    const uppermost = nodes.length ? Math.min(...nodes.map((node) => node.position.y)) : 112;
    setNodes((ns) => [
      ...ns,
      {
        id,
        type: "unitNode",
        position: { x: Math.ceil((rightmost + 336) / 20) * 20, y: Math.round(uppermost / 20) * 20 },
        data: {
          unitType: item.unitType,
          labelFa: item.labelFa,
          labelEn: item.labelEn,
        } satisfies UnitNodeData,
      },
    ]);
    markDirty();
  }

  async function handleSaveGraph() {
    if (readOnly) return;
    await persistGraph("manual");
  }

  async function saveParams() {
    if (readOnly || !selectedType) return;
    if (savingRef.current) return;
    savingRef.current = true;
    setSaving(true);
    setMessage("");
    try {
      const selectedNodeId = selected?.id;
      await api.updateUnitParams(
        projectId,
        selectedType,
        draft,
        isNetwork ? selectedNodeId : undefined,
      );
      setNodes((items) =>
        items.map((node) => {
          const data = node.data as UnitNodeData;
          const isTarget = isNetwork
            ? node.id === selectedNodeId
            : data.unitType === selectedType;
          return isTarget
            ? { ...node, data: { ...data, params: draft, needs_recalc: true } }
            : node;
        })
      );
      setSelected((node) => node ? { ...node, data: { ...(node.data as UnitNodeData), params: draft, needs_recalc: true } } : null);
      markDirty();
      setMessage("پارامترها ذخیره شد — تغییرات فلوشیت نیز خودکار ثبت می‌شود.");
      onParamsSaved?.();
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  }

  const design = (selected?.data as UnitNodeData | undefined)?.design as Record<string, unknown> | undefined;
  const relatedQto = useMemo(
    () => qtoItems.filter((i) => i.source_unit === selectedType),
    [qtoItems, selectedType]
  );
  const relatedTraces = useMemo(
    () => traces.filter((t) => t.unit_type === selectedType),
    [traces, selectedType]
  );

  const palette = (
    <div className="palette docked">
      <div className="palette-heading">
        <p className="muted tiny">واحد موردنظر را جستجو و به فلوشیت اضافه کنید.</p>
        <span className="palette-count">{filteredCatalog.length.toLocaleString("fa-IR")} / {catalog.length.toLocaleString("fa-IR")}</span>
      </div>
      <label className="palette-search">
        <span aria-hidden="true">⌕</span>
        <input
          type="search"
          value={catalogSearch}
          onChange={(event) => setCatalogSearch(event.target.value)}
          placeholder="جستجوی نام فارسی، انگلیسی یا کد…"
          aria-label="جستجوی واحدهای فرایندی"
        />
      </label>
      <div className="palette-list">
        {filteredCatalog.map((item) => (
          <button key={item.unitType} type="button" disabled={readOnly} onClick={() => addUnit(item)}>
            <span>{item.labelFa}</span>
            <small>{item.labelEn || item.unitType}</small>
          </button>
        ))}
        {filteredCatalog.length === 0 && (
          <p className="palette-no-results">واحدی با این عبارت پیدا نشد.</p>
        )}
      </div>
      <div className="palette-footer">
        {!readOnly && <button type="button" className="primary palette-save-button" onClick={handleSaveGraph} disabled={saving}>
          {saving ? "در حال ذخیره…" : dirty ? `${saveLabel} •` : saveLabel}
        </button>}
        {readOnly && <p className="auto-save-note">حالت مشاهده — ویرایش برای این حساب غیرفعال است.</p>}
        {!readOnly && dirty && <p className="unsaved-note">تغییرات در صف ذخیره خودکار هستند.</p>}
        {!readOnly && !dirty && !saving && <p className="auto-save-note">ذخیره خودکار فعال است</p>}
        {message && <p className="muted tiny" role="status">{message}</p>}
      </div>
    </div>
  );

  const issueCount = graphCheck.errors + graphCheck.warnings;
  const qualityState = graphCheck.errors ? "has-errors" : graphCheck.warnings ? "has-warnings" : "is-clean";

  const canvas = (
    <div className="flow-canvas docked">
      <div className="flow-canvas-toolbar" aria-label="ابزارهای فلوشیت">
        <div className="flow-toolbar-actions">
          <button type="button" className="flow-tool-primary" onClick={handleAutoLayout} disabled={readOnly || nodes.length === 0}>
            <span aria-hidden="true">⌘</span> چیدمان خودکار
          </button>
          <button type="button" className="flow-tool-secondary" onClick={handleFitView} disabled={nodes.length === 0}>
            <span aria-hidden="true">⌖</span> نمایش همه
          </button>
        </div>
        <div className="flow-toolbar-status">
          <span className="flow-count-pill">{nodes.length.toLocaleString("fa-IR")} واحد</span>
          <span className="flow-count-pill">{edges.length.toLocaleString("fa-IR")} اتصال</span>
          <button
            type="button"
            className={`flow-quality-trigger ${qualityState}`}
            onClick={() => setShowDiagnostics((open) => !open)}
            aria-expanded={showDiagnostics}
            aria-controls="flow-quality-panel"
          >
            کنترل کیفیت
            <span className="flow-quality-count">{issueCount.toLocaleString("fa-IR")}</span>
          </button>
        </div>
      </div>

      {showDiagnostics && (
        <section className="flow-quality-panel" id="flow-quality-panel" aria-label="گزارش کنترل کیفیت فلوشیت">
          <div className="flow-quality-head">
            <div>
              <strong>کنترل ساختار فلوشیت</strong>
              <small>بررسی اتصال‌ها و حلقه‌های جریان</small>
            </div>
            <button type="button" onClick={() => setShowDiagnostics(false)} aria-label="بستن گزارش">×</button>
          </div>
          <div className="flow-quality-summary">
            <span className="quality-error">خطا {graphCheck.errors.toLocaleString("fa-IR")}</span>
            <span className="quality-warning">هشدار {graphCheck.warnings.toLocaleString("fa-IR")}</span>
            <span className="quality-info">اطلاع {graphCheck.infos.toLocaleString("fa-IR")}</span>
          </div>
          {graphCheck.issues.length === 0 ? (
            <div className="flow-quality-clean">
              <b>ساختار اتصال‌ها سالم است.</b>
              <span>مورد ساختاری قابل گزارش در گراف فعلی پیدا نشد.</span>
            </div>
          ) : (
            <ul className="flow-quality-list">
              {graphCheck.issues.map((issue) => (
                <li key={issue.id} className={`quality-issue quality-${issue.severity}`}>
                  <span className="quality-issue-mark" aria-hidden="true">
                    {issue.severity === "error" ? "!" : issue.severity === "warning" ? "△" : "i"}
                  </span>
                  <span>
                    <strong>{issue.title}</strong>
                    <small>{issue.description}</small>
                  </span>
                </li>
              ))}
            </ul>
          )}
          <p className="flow-quality-note">این کنترل، ساختار گراف را بررسی می‌کند و جایگزین بازبینی مهندسی یا تأیید محاسبات طراحی نیست.</p>
        </section>
      )}

      <ReactFlow
        nodes={nodes}
        edges={renderedEdges}
        onNodesChange={handleNodesChange}
        onEdgesChange={handleEdgesChange}
        onConnect={onConnect}
        connectionLineType={ConnectionLineType.SmoothStep}
        snapToGrid
        snapGrid={[20, 20]}
        nodesDraggable={!readOnly}
        nodesConnectable={!readOnly}
        edgesReconnectable={!readOnly}
        deleteKeyCode={readOnly ? null : ["Backspace", "Delete"]}
        onSelectionChange={onSelectionChange}
        nodeTypes={nodeTypes}
        onInit={setFlowInstance}
        onMoveEnd={(event, nextViewport) => {
          setViewport(nextViewport);
          if (event && !readOnly) markDirty();
        }}
        defaultViewport={normalizeViewport(initialViewport)}
        fitView={!hasStoredViewport(initialViewport)}
        fitViewOptions={{ padding: 0.2 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={22} size={1} color="#cfe3e4" />
        <MiniMap pannable zoomable position="bottom-left" style={{ width: 148, height: 92 }} />
        <Controls position="bottom-right" />
      </ReactFlow>
    </div>
  );

  const inspector = (
    <UnitInspector
      schema={schema}
      draft={draft}
      setDraft={setDraft}
      design={design}
      relatedQto={relatedQto}
      relatedTraces={relatedTraces}
      saving={saving}
      readOnly={readOnly}
      onSaveParams={saveParams}
    />
  );

  return { palette, canvas, inspector, message, dirty };
}
