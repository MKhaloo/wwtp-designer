import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";

type Props = { isAuthenticated: boolean; isAdmin?: boolean; canCreate?: boolean };

const standardNames: Record<string, string> = {
  dwa_a131: "DWA-A 131",
  metcalf_eddy: "Metcalf & Eddy",
  qasim: "Qasim",
};

const dateLabel = (value?: string) => {
  if (!value) return "تاریخ ثبت نامشخص";
  return new Date(value).toLocaleDateString("fa-IR", { year: "numeric", month: "short", day: "numeric" });
};

export default function ProjectListPage({ isAuthenticated, isAdmin = false, canCreate = true }: Props) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [name, setName] = useState("تصفیه‌خانه نمونه شهری");
  const [capacity, setCapacity] = useState(10000);
  const [standardId, setStandardId] = useState("dwa_a131");
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: api.listProjects,
    enabled: isAuthenticated,
    retry: false,
  });
  const standardsQuery = useQuery({
    queryKey: ["standards"],
    queryFn: api.standards,
    staleTime: 1000 * 60 * 30,
  });
  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: api.adminUsers,
    enabled: isAuthenticated && isAdmin,
    retry: false,
  });

  const projects = projectsQuery.data || [];
  const standards = standardsQuery.data || [];
  const filteredProjects = useMemo(() => {
    const needle = search.trim().toLocaleLowerCase();
    if (!needle) return projects;
    return projects.filter((project) =>
      [project.name, project.standard_id, String(project.capacity_m3_d)]
        .some((value) => value.toLocaleLowerCase().includes(needle)),
    );
  }, [projects, search]);
  const totalCapacity = projects.reduce((sum, project) => sum + project.capacity_m3_d, 0);

  const create = useMutation({
    mutationFn: () => api.createProject({
      name: name.trim(),
      capacity_m3_d: capacity,
      standard_id: standardId,
      bod_mg_l: 250,
    }),
    onSuccess: async (project) => {
      await qc.invalidateQueries({ queryKey: ["projects"] });
      navigate(`/projects/${project.id}`);
    },
  });

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    create.mutate();
  }

  return (
    <div className="dashboard-page">
      <section className="dashboard-hero">
        <div className="dashboard-hero-copy">
          <div className="dashboard-eyebrow"><span className="dashboard-live-dot" /> WORKSPACE / ENGINEERING SUITE</div>
          <h1>طراحی مهندسی،<br /><em>از ایده تا اجرا.</em></h1>
          <p>محیط یکپارچه طراحی فرایندی تصفیه‌خانه فاضلاب؛ از تعریف مبانی و ترسیم فلوشیت تا محاسبات، شبکه جمع‌آوری، متره و گزارش‌های قابل ردیابی.</p>
          <div className="dashboard-hero-actions">
            {isAuthenticated && canCreate ? <button className="dashboard-primary-cta" type="button" onClick={() => { setShowCreate(true); document.getElementById("create-project")?.scrollIntoView({ behavior: "smooth", block: "center" }); }}>＋ ایجاد پروژه جدید</button> : isAuthenticated ? <span className="dashboard-hero-note">دسترسی شما فقط برای مشاهده پروژه‌هاست.</span> : <button className="dashboard-primary-cta" type="button" onClick={() => window.dispatchEvent(new Event("wwtp:open-login"))}>ورود به محیط مهندسی ←</button>}
            <span className="dashboard-hero-note"><span className="dashboard-shield">✓</span> محاسبات مستند و قابل بازبینی</span>
          </div>
        </div>
        <div className="dashboard-hero-visual" aria-label="نمای شماتیک فرایند تصفیه">
          <div className="hero-visual-top"><span>PROCESS OVERVIEW</span><span className="hero-visual-live">● LIVE WORKSPACE</span></div>
          <div className="hero-flow">
            <div className="hero-flow-node"><span className="hero-flow-icon">≋</span><b>ورودی</b><small>Influent</small></div>
            <i />
            <div className="hero-flow-node"><span className="hero-flow-icon">▤</span><b>تصفیه اولیه</b><small>Primary</small></div>
            <i />
            <div className="hero-flow-node hero-flow-node-active"><span className="hero-flow-icon">◉</span><b>هوادهی</b><small>Biological</small></div>
            <i />
            <div className="hero-flow-node"><span className="hero-flow-icon">✳</span><b>گندزدایی</b><small>Effluent</small></div>
          </div>
          <div className="hero-visual-bottom">
            <div><small>DESIGN FRAMEWORK</small><strong>DWA · M&E · Qasim</strong></div>
            <div className="hero-visual-bars"><span /><span /><span /><span /><span /><span /><span /></div>
          </div>
          <div className="hero-orbit hero-orbit-one" /><div className="hero-orbit hero-orbit-two" />
        </div>
        <div className="dashboard-hero-index">01 <span>/</span> ENGINEERING</div>
      </section>

      <section className="dashboard-metrics" aria-label="خلاصه وضعیت">
        <article className="dashboard-metric"><span className="metric-icon">▦</span><div><small>پروژه‌های شما</small><strong>{isAuthenticated ? projects.length.toLocaleString("fa-IR") : "—"}</strong></div><span className="metric-caption">Projects</span></article>
        <article className="dashboard-metric"><span className="metric-icon">◉</span><div><small>ظرفیت طراحی‌شده</small><strong>{isAuthenticated ? totalCapacity.toLocaleString("fa-IR") : "—"}</strong></div><span className="metric-caption">m³/day</span></article>
        <article className="dashboard-metric"><span className="metric-icon">⌘</span><div><small>مراجع طراحی</small><strong>{standards.length.toLocaleString("fa-IR")}</strong></div><span className="metric-caption">Standards</span></article>
        <article className="dashboard-metric"><span className="metric-icon">♙</span><div><small>{isAdmin ? "کاربران فعال" : "فضای کاری"}</small><strong>{isAdmin ? (usersQuery.data?.filter((user) => user.is_active).length ?? "—") : (isAuthenticated ? "آماده" : "مهمان")}</strong></div><span className="metric-caption">{isAdmin ? "Team members" : "Secure access"}</span></article>
      </section>

      <div className="dashboard-section-heading">
        <div><span className="dashboard-section-kicker">YOUR ENGINEERING WORK</span><h2>فضای پروژه‌ها</h2><p>پروژه‌های اخیر را ادامه دهید یا یک طراحی تازه را آغاز کنید.</p></div>
        {isAuthenticated && canCreate && <button className="dashboard-outline-cta" type="button" onClick={() => { setShowCreate(true); document.getElementById("create-project")?.scrollIntoView({ behavior: "smooth", block: "center" }); }}>＋ پروژه جدید</button>}
      </div>

      <section className="dashboard-work-grid">
        <div className="dashboard-projects-card">
          <div className="dashboard-card-head">
            <div><h3>پروژه‌های اخیر</h3><span>{projects.length.toLocaleString("fa-IR")} پروژه در دسترس</span></div>
            <label className="dashboard-search"><span>⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="جستجوی نام یا ظرفیت…" aria-label="جستجوی پروژه‌ها" /></label>
          </div>
          {!isAuthenticated ? (
            <div className="dashboard-empty"><span className="dashboard-empty-icon">⌑</span><strong>برای مشاهده پروژه‌ها وارد شوید</strong><p>با حساب سازمانی خود وارد شوید تا پروژه‌ها و طراحی‌های ذخیره‌شده در دسترس باشند.</p></div>
          ) : projectsQuery.isLoading ? (
            <div className="dashboard-loading">در حال دریافت پروژه‌ها…</div>
          ) : projectsQuery.isError ? (
            <div className="dashboard-empty"><strong>دریافت پروژه‌ها ناموفق بود</strong><p>{(projectsQuery.error as Error).message}</p><button type="button" className="dashboard-outline-cta" onClick={() => projectsQuery.refetch()}>تلاش دوباره</button></div>
          ) : filteredProjects.length === 0 ? (
            <div className="dashboard-empty"><span className="dashboard-empty-icon">⌑</span><strong>{search ? "پروژه‌ای با این مشخصات پیدا نشد" : "هنوز پروژه‌ای ایجاد نشده است"}</strong><p>{search ? "عبارت جستجو را تغییر دهید." : "اولین پروژه را بسازید تا طراحی فرایندی و شبکه را آغاز کنید."}</p></div>
          ) : (
            <div className="dashboard-project-list">
              {filteredProjects.map((project, index) => (
                <Link to={`/projects/${project.id}`} className="dashboard-project-row" key={project.id}>
                  <span className="dashboard-project-number">{String(index + 1).padStart(2, "0")}</span>
                  <span className="dashboard-project-symbol">▤</span>
                  <span className="dashboard-project-info"><strong>{project.name}</strong><small>{standardNames[project.standard_id] || project.standard_id} <i /> {dateLabel(project.updated_at || project.created_at)}</small></span>
                  <span className="dashboard-project-capacity"><strong>{project.capacity_m3_d.toLocaleString("fa-IR")}</strong><small>m³/day</small></span>
                  <span className="dashboard-project-open">باز کردن <b>←</b></span>
                </Link>
              ))}
            </div>
          )}
          <div className="dashboard-projects-foot"><span><i /> ذخیره‌سازی متصل به پایگاه داده</span><span>دسترسی بر اساس نقش و پروژه</span></div>
        </div>

        <aside className={`dashboard-create-card ${showCreate ? "is-highlighted" : ""}`} id="create-project">
          <div className="dashboard-create-top"><span className="dashboard-create-icon">＋</span><span className="dashboard-section-kicker">NEW DESIGN</span></div>
          <h3>شروع یک پروژه جدید</h3>
          <p>مبنای طراحی را مشخص کنید؛ ساختار اولیه فلوشیت و شبکه به‌صورت خودکار آماده می‌شود.</p>
          <form className="dashboard-create-form" onSubmit={onSubmit}>
            <label>نام پروژه<input value={name} onChange={(event) => setName(event.target.value)} required minLength={2} /></label>
            <label>ظرفیت متوسط (m³/day)<input type="number" min={1} max={10000000} value={capacity} onChange={(event) => setCapacity(Number(event.target.value))} required /></label>
            <label>مرجع طراحی<select value={standardId} onChange={(event) => setStandardId(event.target.value)}>{standards.filter((standard) => standard.id !== "network_gravity").map((standard) => <option key={standard.id} value={standard.id}>{standard.name_fa} · {standard.reference?.edition || standard.maturity}</option>)}</select></label>
            {standards.find((standard) => standard.id === standardId)?.reference && <div className="dashboard-reference-note"><span>✓</span><div><strong>{standards.find((standard) => standard.id === standardId)?.reference?.title_fa}</strong><small>وضعیت پیاده‌سازی: {standards.find((standard) => standard.id === standardId)?.reference?.implementation_status} · راستی‌آزمایی: {standards.find((standard) => standard.id === standardId)?.reference?.verification_status}</small></div></div>}
            <button type="submit" className="dashboard-primary-cta full" disabled={!isAuthenticated || !canCreate || create.isPending || capacity <= 0}>{create.isPending ? "در حال ایجاد پروژه…" : "ایجاد پروژه و ورود به طراحی ←"}</button>
          </form>
          {create.isError && <p className="field-error" role="alert">{(create.error as Error).message}</p>}
          {!isAuthenticated ? <small className="dashboard-login-hint">برای ایجاد و ذخیره پروژه، ابتدا وارد سامانه شوید.</small> : !canCreate ? <small className="dashboard-login-hint">نقش مشاهده‌گر اجازه ایجاد پروژه جدید ندارد.</small> : null}
        </aside>
      </section>

      <section className="dashboard-bottom-strip">
        <div><span className="dashboard-bottom-icon">⌘</span><div><strong>مبنای طراحی شفاف</strong><small>نسخه مرجع، وضعیت پیاده‌سازی و راستی‌آزمایی مشخص است.</small></div></div>
        <div><span className="dashboard-bottom-icon">⌁</span><div><strong>محاسبات قابل ردیابی</strong><small>نتایج به ورودی‌ها، فلوشیت و فرمول‌های استفاده‌شده متصل‌اند.</small></div></div>
        <div><span className="dashboard-bottom-icon">▤</span><div><strong>گزارش مهندسی</strong><small>خروجی‌های PDF و Excel بر اساس اجرای مشخص طراحی تولید می‌شوند.</small></div></div>
      </section>
    </div>
  );
}
