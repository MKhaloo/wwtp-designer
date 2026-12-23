import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

type Props = { isAuthenticated: boolean };

export default function ProjectListPage({ isAuthenticated }: Props) {
  const qc = useQueryClient();
  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: api.listProjects,
    enabled: isAuthenticated,
    retry: false,
  });
  const { data: standards = [] } = useQuery({
    queryKey: ["standards"],
    queryFn: api.standards,
  });
  const [name, setName] = useState("تصفیه‌خانه نمونه شهری");
  const [capacity, setCapacity] = useState(10000);
  const [standardId, setStandardId] = useState("dwa_a131");

  const create = useMutation({
    mutationFn: () =>
      api.createProject({
        name,
        capacity_m3_d: capacity,
        standard_id: standardId,
        bod_mg_l: 250,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    create.mutate();
  }

  return (
    <div className="page">
      <section className="hero-strip">
        <h1>کارگاه طراحی تصفیه‌خانه</h1>
        <p>
          از تعریف پروژه تا طراحی واحدها، متره و برآورد — با برگه راهنما و فرمول برای هر واحد فرایندی.
          استاندارد فعال پیش‌فرض مسیر DWA است.
        </p>
      </section>

      <div className="layout-two">
        <section className="panel">
          <h2>پروژه‌های شما</h2>
          <p className="muted">یک پروژه را باز کنید یا مورد جدید بسازید.</p>
          {!isAuthenticated ? (
            <p className="muted">برای مشاهده و مدیریت پروژه‌ها، ابتدا وارد حساب کاربری شوید.</p>
          ) : isLoading ? (
            <p className="muted">در حال بارگذاری…</p>
          ) : projects.length === 0 ? (
            <p className="muted">هنوز پروژه‌ای نیست. از پنل کناری شروع کنید.</p>
          ) : (
            <ul className="project-list">
              {projects.map((p) => (
                <li key={p.id}>
                  <Link to={`/projects/${p.id}`}>
                    <div>
                      <strong>{p.name}</strong>
                      <span>
                        {p.capacity_m3_d.toLocaleString("fa-IR")} m³/d · {p.standard_id}
                      </span>
                    </div>
                    <span>باز کردن ←</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="panel">
          <h2>پروژه جدید</h2>
          <p className="muted">حداقل اطلاعات برای شروع طراحی ASP.</p>
          <form className="form-grid" onSubmit={onSubmit}>
            <label>
              نام پروژه
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
            <label>
              ظرفیت میانگین (m³/d)
              <input
                type="number"
                value={capacity}
                onChange={(e) => setCapacity(Number(e.target.value))}
                required
              />
            </label>
            <label>
              استاندارد طراحی
              <select value={standardId} onChange={(e) => setStandardId(e.target.value)}>
                {standards.filter((s) => s.id !== "network_gravity").map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name_fa} · {s.reference?.edition || s.maturity}
                  </option>
                ))}
              </select>
            </label>
            {standards.find((s) => s.id === standardId)?.reference && (
              <div className="reference-preview">
                <b>{standards.find((s) => s.id === standardId)?.reference?.title_fa}</b>
                <span>وضعیت پیاده‌سازی: {standards.find((s) => s.id === standardId)?.reference?.implementation_status}</span>
                <span>راستی‌آزمایی: {standards.find((s) => s.id === standardId)?.reference?.verification_status}</span>
              </div>
            )}
            <button type="submit" className="primary" disabled={!isAuthenticated || create.isPending}>
              ایجاد و ادامه
            </button>
          </form>
          {create.isError && <p className="error">{(create.error as Error).message}</p>}
        </section>
      </div>
    </div>
  );
}
