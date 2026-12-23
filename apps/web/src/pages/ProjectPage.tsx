import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, type BoqLine, type DesignKind, type Project, type QtoItem } from "../api";
import GovernancePanel from "../components/GovernancePanel";
import DesignBasisPanel from "../components/DesignBasisPanel";
import { usePlantGraph } from "../components/FlowEditor";
import { useNetworkGraph } from "../components/NetworkEditor";
import WorkspaceLayout from "../components/WorkspaceLayout";
import EngineeringAnalysisPanel from "../components/EngineeringAnalysisPanel";

type Mode = "wwtp" | "network";

const designKind = (target: Mode): DesignKind => target === "network" ? "network" : "plant";

const MATURITY_FA: Record<string, string> = {
  ready: "آماده مهندسی",
  partial: "توسعه‌یافته / نیازمند کنترل",
  placeholder: "در حال توسعه",
};

const IMPLEMENTATION_FA: Record<string, string> = {
  partial: "پیاده‌سازی جزئی",
  experimental: "پیاده‌سازی آزمایشی",
  planned: "برنامه‌ریزی‌شده",
  future_plugin: "افزونه آینده",
  complete: "پیاده‌سازی کامل",
};

const VERIFICATION_FA: Record<string, string> = {
  internal_sanity_only: "کنترل داخلی اولیه",
  not_started: "راستی‌آزمایی‌نشده",
  benchmark_verified: "تأیید با بنچمارک",
  independently_verified: "راستی‌آزمایی مستقل",
};

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "خطای پیش‌بینی‌نشده";
}

type Props = { isAuthenticated: boolean };

export default function ProjectPage({ isAuthenticated }: Props) {
  const { id } = useParams();
  const projectId = Number(id);
  const validProjectId = Number.isInteger(projectId) && projectId > 0;
  const qc = useQueryClient();
  const [mode, setMode] = useState<Mode>("wwtp");
  const [basisOpen, setBasisOpen] = useState(false);
  const [governanceOpen, setGovernanceOpen] = useState(false);
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [analysisStale, setAnalysisStale] = useState(false);
  const [qtoByMode, setQtoByMode] = useState<Record<Mode, QtoItem[]>>({ wwtp: [], network: [] });
  const [estimateByMode, setEstimateByMode] = useState<Record<Mode, BoqLine[]>>({ wwtp: [], network: [] });

  const projectQuery = useQuery({ queryKey: ["project", projectId], queryFn: () => api.getProject(projectId), enabled: validProjectId && isAuthenticated, retry: false });
  const permissionsQuery = useQuery({ queryKey: ["project-permissions", projectId], queryFn: () => api.projectPermissions(projectId), enabled: validProjectId && isAuthenticated, retry: false });
  const isReadOnly = !permissionsQuery.data?.can_edit;
  const standardsQuery = useQuery({ queryKey: ["standards"], queryFn: api.standards });
  const flowsheetQuery = useQuery({
    queryKey: ["flowsheet", projectId], queryFn: () => api.getFlowsheet(projectId), enabled: validProjectId && isAuthenticated, retry: false, refetchOnWindowFocus: false,
  });
  const networkQuery = useQuery({
    queryKey: ["network", projectId], queryFn: () => api.getNetwork(projectId), enabled: validProjectId && isAuthenticated, retry: false, refetchOnWindowFocus: false,
  });
  const latestPlantDesignQuery = useQuery({
    queryKey: ["design", projectId, "wwtp"], queryFn: () => api.latestDesign(projectId, "plant"), enabled: validProjectId && isAuthenticated, retry: false,
  });
  const latestNetworkDesignQuery = useQuery({
    queryKey: ["design", projectId, "network"], queryFn: () => api.latestDesign(projectId, "network"), enabled: validProjectId && isAuthenticated, retry: false,
  });

  const project = projectQuery.data;
  const standards = standardsQuery.data || [];
  const latestPlantDesign = latestPlantDesignQuery.data;
  const latestNetworkDesign = latestNetworkDesignQuery.data;

  const updateBasis = useMutation({
    mutationFn: (body: Partial<Project>) => api.updateProject(projectId, body),
    onSuccess: (updated) => {
      qc.setQueryData(["project", projectId], updated);
      setQtoByMode({ wwtp: [], network: [] });
      setEstimateByMode({ wwtp: [], network: [] });
      setAnalysisStale(true);
      setAnalysisOpen(false);
    },
  });
  const updateStandard = useMutation({
    mutationFn: (standard_id: string) => api.updateProject(projectId, { standard_id }),
    onSuccess: (updated) => {
      qc.setQueryData(["project", projectId], updated);
      setQtoByMode((current) => ({ ...current, wwtp: [] }));
      setEstimateByMode((current) => ({ ...current, wwtp: [] }));
      setAnalysisStale(true);
      setAnalysisOpen(false);
    },
  });

  async function invalidateAfterRun(target: Mode) {
    await qc.invalidateQueries({ queryKey: ["design", projectId, target] });
    await qc.invalidateQueries({ queryKey: [target === "network" ? "network" : "flowsheet", projectId] });
    await qc.invalidateQueries({ queryKey: ["project", projectId] });
    setQtoByMode((current) => ({ ...current, [target]: [] }));
    setEstimateByMode((current) => ({ ...current, [target]: [] }));
  }

  const runPlantDesign = useMutation({
    mutationFn: () => api.runDesign(projectId),
    onSuccess: async () => {
      await invalidateAfterRun("wwtp");
      setAnalysisStale(false);
    },
  });
  const runNetworkDesign = useMutation({
    mutationFn: () => api.runNetworkDesign(projectId),
    onSuccess: async () => {
      await invalidateAfterRun("network");
      setAnalysisStale(false);
    },
  });
  const runQto = useMutation({
    mutationFn: ({ target, designRunId }: { target: Mode; designRunId: number }) => api.runQto(projectId, designKind(target), designRunId),
    onSuccess: (items, { target }) => {
      setQtoByMode((current) => ({ ...current, [target]: items }));
      setEstimateByMode((current) => ({ ...current, [target]: [] }));
    },
  });
  const runEstimate = useMutation({
    mutationFn: ({ target, designRunId }: { target: Mode; designRunId: number }) => api.runEstimate(projectId, designKind(target), designRunId),
    onSuccess: (items, { target }) => setEstimateByMode((current) => ({ ...current, [target]: items })),
  });
  const downloadReport = useMutation({
    mutationFn: ({ format, target, designRunId }: { format: "pdf" | "excel"; target: Mode; designRunId: number }) =>
      api.downloadReport(projectId, format, designKind(target), designRunId),
    onSuccess: (blob, { format, target, designRunId }) => {
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `project-${projectId}-${target}-run-${designRunId}.${format === "excel" ? "xlsx" : "pdf"}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    },
  });

  const plantDesign = runPlantDesign.data || latestPlantDesign;
  const networkDesign = runNetworkDesign.data || latestNetworkDesign;

  const plantPanels = usePlantGraph({
    projectId,
    standardId: project?.standard_id || "dwa_a131",
    initialNodes: flowsheetQuery.data?.nodes || [],
    initialEdges: flowsheetQuery.data?.edges || [],
    initialViewport: flowsheetQuery.data?.viewport,
    unitParams: project?.unit_params,
    qtoItems: qtoByMode.wwtp,
    traces: plantDesign?.traces || [],
    onSaved: () => {
      setAnalysisStale(true);
      setAnalysisOpen(false);
      return qc.invalidateQueries({ queryKey: ["flowsheet", projectId] });
    },
    onParamsSaved: () => {
      setAnalysisStale(true);
      setAnalysisOpen(false);
      return qc.invalidateQueries({ queryKey: ["project", projectId] });
    },
    readOnly: isReadOnly,
  });
  const networkPanels = useNetworkGraph({
    projectId,
    initialNodes: networkQuery.data?.nodes || [],
    initialEdges: networkQuery.data?.edges || [],
    initialViewport: networkQuery.data?.viewport,
    unitParams: project?.unit_params,
    qtoItems: qtoByMode.network,
    traces: networkDesign?.traces || [],
    onSaved: () => {
      setAnalysisStale(true);
      setAnalysisOpen(false);
      return qc.invalidateQueries({ queryKey: ["network", projectId] });
    },
    onParamsSaved: () => {
      setAnalysisStale(true);
      setAnalysisOpen(false);
      return qc.invalidateQueries({ queryKey: ["project", projectId] });
    },
    readOnly: isReadOnly,
  });

  if (!validProjectId) {
    return <div className="page workspace-page"><div className="fatal-state"><h2>شناسه پروژه نامعتبر است</h2><Link to="/">بازگشت به پروژه‌ها</Link></div></div>;
  }
  if (!isAuthenticated) {
    return <div className="page workspace-page"><div className="fatal-state">
      <h2>برای ورود به محیط طراحی، احراز هویت کنید</h2>
      <p>پس از ورود، اطلاعات پروژه و فلوشیت بارگذاری می‌شود.</p>
      <Link to="/">بازگشت و ورود به سامانه</Link>
    </div></div>;
  }
  if (projectQuery.isLoading) {
    return <div className="page workspace-page"><div className="loading-state"><span className="spinner" />در حال بارگذاری پروژه…</div></div>;
  }
  if (projectQuery.isError || !project) {
    return (
      <div className="page workspace-page"><div className="fatal-state">
        <h2>پروژه در دسترس نیست</h2><p>{errorMessage(projectQuery.error)}</p>
        <button type="button" onClick={() => projectQuery.refetch()}>تلاش دوباره</button><Link to="/">بازگشت به فهرست</Link>
      </div></div>
    );
  }

  const active = mode === "network" ? networkPanels : plantPanels;
  const activeDesign = mode === "network" ? networkDesign : plantDesign;
  const activeRun = mode === "network" ? runNetworkDesign : runPlantDesign;
  const activeGraphQuery = mode === "network" ? networkQuery : flowsheetQuery;
  const graphNeedsRecalc = Boolean(activeGraphQuery.data?.nodes.some((node) => {
    const data = node.data as Record<string, unknown>;
    return data.needs_recalc === true;
  }));
  const analysisDisabled = !activeDesign || active.dirty || graphNeedsRecalc || analysisStale;
  const activeQto = qtoByMode[mode];
  const activeEstimate = estimateByMode[mode];
  const selectedStd = standards.find((standard) => standard.id === project.standard_id);
  const activeStd = mode === "network"
    ? standards.find((standard) => standard.id === "network_gravity")
    : selectedStd;
  const activeReference = activeStd?.reference;
  const graphReady = Boolean(activeGraphQuery.data);
  const canRunDesign = graphReady && !active.dirty && !isReadOnly && activeStd?.maturity !== "placeholder";
  const estimateTotal = activeEstimate.reduce((sum, item) => sum + item.total_price, 0);
  const operationError = activeRun.error || runQto.error || runEstimate.error || downloadReport.error || updateStandard.error;
  const operationMessage = operationError
    ? errorMessage(operationError)
    : activeRun.isPending ? "موتور طراحی در حال محاسبه و ثبت ردپای فرمول‌هاست…"
      : runQto.isPending ? "در حال تولید متره از آخرین اجرای طراحی…"
        : runEstimate.isPending ? "در حال نگاشت اقلام متره به ردیف‌های برآورد…"
          : downloadReport.isPending ? "در حال تولید و دریافت گزارش مهندسی…"
          : active.dirty ? "پیش از اجرای طراحی، تغییرات گراف را ذخیره کنید." : "";

  const toolbar = (
    <div className="workspace-toolbar workspace-toolbar-refined">
      <div className="workspace-toolbar-row workspace-toolbar-primary">
        <div className="toolbar-status">
          <Link to="/">← پروژه‌ها</Link>
          <span className="toolbar-separator">/</span>
          <strong title={project.name}>{project.name}</strong>
          <span className="project-capacity-chip">{project.capacity_m3_d.toLocaleString("fa-IR")} m³/day</span>
        </div>
        <div className="workspace-toolbar-controls">
          <div className="mode-switch" role="tablist" aria-label="حالت طراحی">
            <button type="button" role="tab" aria-selected={mode === "wwtp"} className={mode === "wwtp" ? "active" : ""} onClick={() => setMode("wwtp")}>تصفیه‌خانه</button>
            <button type="button" role="tab" aria-selected={mode === "network"} className={mode === "network" ? "active" : ""} onClick={() => setMode("network")}>شبکه جمع‌آوری</button>
          </div>
          <div className="workspace-toolbar-utilities">
            <button type="button" className="basis-trigger" onClick={() => setGovernanceOpen(true)}>نسخه‌ها و بازبینی</button>
            <button type="button" className="basis-trigger" disabled={isReadOnly} onClick={() => setBasisOpen(true)}>مبنای طراحی</button>
            <button
              type="button"
              className="engineering-analysis-trigger"
              disabled={analysisDisabled}
              onClick={() => setAnalysisOpen(true)}
              title={analysisDisabled ? "پس از ذخیره تغییرات، اجرای طراحی را دوباره انجام دهید." : "مشاهده تحلیل مهندسی آخرین اجرای طراحی"}
            >
              {mode === "network" ? "پروفیل هیدرولیکی" : "بار جرمی آلاینده‌ها"}
            </button>
          </div>
        </div>
      </div>

      <div className="workspace-toolbar-row workspace-toolbar-context">
        <div className="workspace-reference-select">
          {mode === "wwtp" ? (
            <label className="inline-label compact">
              <span>مرجع محاسبات</span>
              <select disabled={isReadOnly || updateStandard.isPending || standardsQuery.isError} value={project.standard_id} onChange={(e) => updateStandard.mutate(e.target.value)}>
                {standards.filter((standard) => standard.id !== "network_gravity").map((standard) => (
                  <option key={standard.id} value={standard.id}>{standard.name_fa}</option>
                ))}
              </select>
            </label>
          ) : (
            <div className="workspace-network-reference">
              <span>مرجع محاسبات</span>
              <strong>شبکه جمع‌آوری ثقلی</strong>
            </div>
          )}
        </div>
        <div className="workspace-reference-status">
          <span className={`maturity maturity-${activeStd?.maturity || "partial"}`}>
            {mode === "network" ? "شبکه مقدماتی" : MATURITY_FA[activeStd?.maturity || "partial"]}
          </span>
          {activeReference && (
            <div className="reference-status" title={activeReference.notes_fa || activeReference.title_fa}>
              <span className="reference-edition"><b>نسخه</b> {activeReference.edition}</span>
              <span className={`assurance assurance-${activeReference.implementation_status}`}>
                {IMPLEMENTATION_FA[activeReference.implementation_status] || activeReference.implementation_status}
              </span>
              <span className={`assurance assurance-${activeReference.verification_status}`}>
                {VERIFICATION_FA[activeReference.verification_status] || activeReference.verification_status}
              </span>
              {activeReference.source_url && <a href={activeReference.source_url} target="_blank" rel="noreferrer">شناسنامه مرجع ↗</a>}
            </div>
          )}
        </div>
      </div>

      <div className="workspace-toolbar-row workspace-toolbar-actions-row">
        <div className="workspace-main-actions">
          <div className="actions tight">
            <button type="button" className="primary" disabled={!canRunDesign || activeRun.isPending} onClick={() => activeRun.mutate()}>{activeRun.isPending ? "در حال طراحی…" : "اجرای طراحی"}</button>
            <button type="button" disabled={isReadOnly || !activeDesign || active.dirty || runQto.isPending} onClick={() => activeDesign && runQto.mutate({ target: mode, designRunId: activeDesign.id })}>متره</button>
            <button type="button" disabled={isReadOnly || !activeDesign || !activeQto.length || runEstimate.isPending} onClick={() => activeDesign && runEstimate.mutate({ target: mode, designRunId: activeDesign.id })}>برآورد</button>
          </div>
          <div className="toolbar-export-actions" aria-label="دریافت گزارش">
            <span>خروجی</span>
            <button type="button" disabled={!activeDesign || downloadReport.isPending} onClick={() => activeDesign && downloadReport.mutate({ format: "pdf", target: mode, designRunId: activeDesign.id })}>PDF</button>
            <button type="button" disabled={!activeDesign || downloadReport.isPending} onClick={() => activeDesign && downloadReport.mutate({ format: "excel", target: mode, designRunId: activeDesign.id })}>Excel</button>
          </div>
        </div>
        <div className="workspace-execution-status">
          {isReadOnly && <span className="readonly-pill">حالت مشاهده فقط</span>}
          {activeDesign && <span className="run-status" title={activeDesign.message}><b>{activeDesign.status}</b> · Run #{activeDesign.id}</span>}
          {estimateTotal > 0 && <span className="estimate-total">برآورد: {estimateTotal.toLocaleString("fa-IR")} ریال</span>}
        </div>
        {operationMessage && <div className={`operation-message workspace-operation-message ${operationError ? "error" : ""}`} role={operationError ? "alert" : "status"}>{operationMessage}</div>}
      </div>
    </div>
  );

  return (
    <div className="page workspace-page">
      {activeGraphQuery.isLoading ? (
        <div className="loading-state"><span className="spinner" />در حال آماده‌سازی محیط طراحی…</div>
      ) : activeGraphQuery.isError ? (
        <div className="fatal-state"><h2>گراف طراحی بارگذاری نشد</h2><p>{errorMessage(activeGraphQuery.error)}</p><button type="button" onClick={() => activeGraphQuery.refetch()}>تلاش دوباره</button></div>
      ) : graphReady ? (
        <WorkspaceLayout storageKey={`nww-eng-${projectId}`} toolbar={toolbar} palette={active.palette} canvas={active.canvas} inspector={active.inspector} canvasTitle={mode === "network" ? "شبکه جمع‌آوری" : "فلو شیت تصفیه"} />
      ) : <p className="muted">گراف طراحی در دسترس نیست.</p>}
      {governanceOpen && <GovernancePanel projectId={projectId} canEdit={!isReadOnly} isAdmin={permissionsQuery.data?.role === "admin"} dirty={plantPanels.dirty || networkPanels.dirty || runPlantDesign.isPending || runNetworkDesign.isPending || updateBasis.isPending || updateStandard.isPending} onClose={() => setGovernanceOpen(false)} onRestore={() => window.location.reload()} />}
      {basisOpen && (
        <DesignBasisPanel
          project={project}
          standardLabel={selectedStd?.name_fa}
          standardMaturity={selectedStd?.maturity}
          standardReference={selectedStd?.reference}
          onClose={() => setBasisOpen(false)}
          onSave={(values) => updateBasis.mutateAsync(values)}
        />
      )}
      {analysisOpen && activeDesign && (
        <EngineeringAnalysisPanel
          mode={mode}
          design={activeDesign}
          onClose={() => setAnalysisOpen(false)}
        />
      )}
    </div>
  );
}
