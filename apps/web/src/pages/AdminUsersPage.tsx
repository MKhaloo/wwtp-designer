import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, type AdminUser } from "../api";
import { AuditList } from "../components/GovernancePanel";

type Props = { currentUsername: string; currentUserId: number | null };

const roleLabels: Record<string, string> = {
  admin: "مدیر سامانه",
  engineer: "مهندس",
  viewer: "مشاهده‌گر",
};

const dateLabel = (value: string | null) => {
  if (!value) return "هنوز وارد نشده";
  return new Date(value).toLocaleString("fa-IR", { dateStyle: "medium", timeStyle: "short" });
};

export default function AdminUsersPage({ currentUsername, currentUserId }: Props) {
  const qc = useQueryClient();
  const usersQuery = useQuery({ queryKey: ["admin-users"], queryFn: api.adminUsers, retry: false });
  const projectsQuery = useQuery({ queryKey: ["admin-projects"], queryFn: api.adminProjects, retry: false });
  const users = usersQuery.data || [];
  const projects = projectsQuery.data || [];

  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"admin" | "engineer" | "viewer">("engineer");
  const [password, setPassword] = useState("");
  const [selectedProject, setSelectedProject] = useState<number | "">("");
  const [selectedUser, setSelectedUser] = useState<number | "">("");
  const [memberRole, setMemberRole] = useState<"editor" | "viewer">("editor");
  const [resetFor, setResetFor] = useState<number | null>(null);
  const [resetPassword, setResetPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [userSearch, setUserSearch] = useState("");

  const selectedProjectData = projects.find((project) => project.id === selectedProject);
  const membersQuery = useQuery({
    queryKey: ["admin-project-members", selectedProject],
    queryFn: () => api.projectMembers(Number(selectedProject)),
    enabled: typeof selectedProject === "number",
    retry: false,
  });
  const members = membersQuery.data || [];
  const availableUsers = useMemo(
    () => users.filter((user) => user.is_active && user.id !== selectedProjectData?.owner_id && !members.some((member) => member.user_id === user.id)),
    [users, selectedProjectData, members],
  );

  const filteredUsers = useMemo(() => {
    const needle = userSearch.trim().toLocaleLowerCase();
    if (!needle) return users;
    return users.filter((user) =>
      [user.full_name, user.username, user.email || "", roleLabels[user.role] || user.role]
        .some((value) => value.toLocaleLowerCase().includes(needle)),
    );
  }, [users, userSearch]);

  const createUser = useMutation({
    mutationFn: () => api.createUser({ username, full_name: fullName, email: email || null, role, password }),
    onSuccess: async () => {
      setUsername(""); setFullName(""); setEmail(""); setPassword(""); setRole("engineer");
      setNotice("حساب کاربری ساخته شد. کاربر در اولین ورود باید رمز خود را تغییر دهد.");
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (error) => setNotice((error as Error).message),
  });

  const updateUser = useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: Partial<Pick<AdminUser, "role" | "is_active">> }) => api.updateUser(id, patch),
    onSuccess: async () => {
      setNotice("دسترسی کاربر به‌روزرسانی شد.");
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (error) => setNotice((error as Error).message),
  });

  const resetUser = useMutation({
    mutationFn: () => api.resetUserPassword(Number(resetFor), resetPassword),
    onSuccess: async () => {
      setResetFor(null); setResetPassword("");
      setNotice("رمز جدید ثبت شد؛ کاربر در ورود بعدی باید آن را تغییر دهد.");
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (error) => setNotice((error as Error).message),
  });

  const setMember = useMutation({
    mutationFn: () => api.setProjectMember(Number(selectedProject), Number(selectedUser), memberRole),
    onSuccess: async () => {
      setSelectedUser("");
      setNotice("دسترسی پروژه ثبت شد.");
      await qc.invalidateQueries({ queryKey: ["admin-project-members", selectedProject] });
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
      await qc.invalidateQueries({ queryKey: ["admin-projects"] });
    },
    onError: (error) => setNotice((error as Error).message),
  });

  const removeMember = useMutation({
    mutationFn: (userId: number) => api.removeProjectMember(Number(selectedProject), userId),
    onSuccess: async () => {
      setNotice("دسترسی پروژه حذف شد.");
      await qc.invalidateQueries({ queryKey: ["admin-project-members", selectedProject] });
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
      await qc.invalidateQueries({ queryKey: ["admin-projects"] });
    },
    onError: (error) => setNotice((error as Error).message),
  });

  function submitUser(event: FormEvent) {
    event.preventDefault();
    setNotice("");
    createUser.mutate();
  }

  function submitMember(event: FormEvent) {
    event.preventDefault();
    if (selectedProject === "" || selectedUser === "") return;
    setNotice("");
    setMember.mutate();
  }

  if (usersQuery.isError) {
    return <div className="admin-page"><div className="admin-error">{(usersQuery.error as Error).message}<p><Link to="/">بازگشت به پروژه‌ها</Link></p></div></div>;
  }

  return (
    <div className="admin-page">
      <section className="admin-hero">
        <div className="admin-hero-copy">
          <div className="admin-eyebrow"><span className="admin-eyebrow-dot" /> مرکز کنترل سامانه</div>
          <h1>مدیریت کاربران و دسترسی‌ها</h1>
          <p>حساب‌های سازمانی، نقش‌ها و دسترسی هر پروژه را از یک نقطه مدیریت کنید.</p>
          <div className="admin-hero-actions">
            <Link to="/" className="admin-secondary-link">← بازگشت به پروژه‌ها</Link>
            <span className="admin-secure-label">دسترسی محدود به مدیران سامانه</span>
          </div>
        </div>
        <div className="admin-hero-stat">
          <span>حساب‌های ثبت‌شده</span>
          <strong>{users.length.toLocaleString("fa-IR")}</strong>
          <small>{users.filter((user) => user.is_active).length.toLocaleString("fa-IR")} حساب فعال</small>
        </div>
        <div className="admin-hero-stat">
          <span>پروژه‌های سامانه</span>
          <strong>{projects.length.toLocaleString("fa-IR")}</strong>
          <small>مالکیت و دسترسی کنترل‌شده</small>
        </div>
      </section>

      {notice && <div className="admin-notice" role="status">{notice}</div>}

      <section className="admin-create-card">
        <div className="admin-section-heading">
          <div><span className="admin-section-kicker">حساب جدید</span><h2>افزودن کاربر</h2></div>
          <span className="admin-section-icon">＋</span>
        </div>
        <form className="admin-user-form" onSubmit={submitUser}>
          <label>نام و نام خانوادگی<input value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="مثلاً مهندس علی رضایی" minLength={2} required /></label>
          <label>نام کاربری<input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="ali.rezaei" pattern="[A-Za-z0-9._-]{3,100}" autoComplete="off" required /></label>
          <label>ایمیل (اختیاری)<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@company.com" /></label>
          <label>نقش کاربر<select value={role} onChange={(event) => setRole(event.target.value as typeof role)}><option value="engineer">مهندس — ایجاد و ویرایش پروژه‌های مجاز</option><option value="viewer">مشاهده‌گر — فقط مشاهده</option><option value="admin">مدیر سامانه — مدیریت کامل</option></select></label>
          <label className="admin-password-field">رمز اولیه (حداقل ۱۲ نویسه)<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={12} autoComplete="new-password" placeholder="یک رمز موقت قوی تعیین کنید" required /></label>
          <div className="admin-form-footer"><span>رمز به‌صورت امن هش می‌شود و کاربر در اولین ورود ملزم به تغییر آن است.</span><button className="primary" type="submit" disabled={createUser.isPending || password.length < 12 || !username.trim() || !fullName.trim()}>{createUser.isPending ? "در حال ساخت…" : "ساخت حساب کاربری"}</button></div>
        </form>
      </section>

      <section className="admin-users-card">
        <div className="admin-section-heading">
          <div><span className="admin-section-kicker">فهرست دسترسی‌ها</span><h2>کاربران سامانه</h2></div>
          <span className="admin-count-pill">{users.length.toLocaleString("fa-IR")} حساب</span>
        </div>
        <div className="admin-users-toolbar">
          <label className="admin-user-search">
            <span aria-hidden="true">⌕</span>
            <input value={userSearch} onChange={(event) => setUserSearch(event.target.value)} placeholder="جستجوی نام، نام کاربری، ایمیل یا نقش…" aria-label="جستجوی کاربران سامانه" />
          </label>
          <span className="admin-users-result-count">{filteredUsers.length.toLocaleString("fa-IR")} نتیجه</span>
        </div>
        {usersQuery.isLoading ? <div className="admin-loading">در حال دریافت کاربران…</div> : users.length === 0 ? <div className="admin-empty">هنوز کاربری ایجاد نشده است.</div> : filteredUsers.length === 0 ? <div className="admin-empty">کاربری با عبارت جستجو‌شده پیدا نشد.</div> : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead><tr><th>کاربر</th><th>نقش</th><th>پروژه‌ها</th><th>آخرین ورود</th><th>وضعیت</th><th>عملیات</th></tr></thead>
              <tbody>
                {filteredUsers.map((user) => {
                  const isSelf = user.id === currentUserId || user.username === currentUsername;
                  return <tr key={user.id}>
                    <td><div className="admin-user-identity"><span className="admin-avatar">{user.full_name.trim().slice(0, 1)}</span><span><strong>{user.full_name}</strong><small>@{user.username}{user.email ? " · " + user.email : ""}</small></span></div></td>
                    <td><select aria-label={`نقش ${user.username}`} value={user.role} disabled={isSelf || updateUser.isPending} onChange={(event) => updateUser.mutate({ id: user.id, patch: { role: event.target.value as AdminUser["role"] } })}><option value="admin">مدیر</option><option value="engineer">مهندس</option><option value="viewer">مشاهده‌گر</option></select></td>
                    <td><span className="admin-project-count">{user.project_count}</span></td>
                    <td><span className="admin-last-login">{dateLabel(user.last_login_at)}</span></td>
                    <td><span className={`admin-status ${user.is_active ? "is-active" : "is-inactive"}`}>{user.is_active ? "فعال" : "غیرفعال"}</span>{user.must_change_password && <small className="admin-password-required">تغییر رمز در ورود</small>}</td>
                    <td><div className="admin-row-actions"><button type="button" className="admin-action" disabled={isSelf || updateUser.isPending} onClick={() => updateUser.mutate({ id: user.id, patch: { is_active: !user.is_active } })}>{user.is_active ? "غیرفعال‌سازی" : "فعال‌سازی"}</button><button type="button" className="admin-action subtle" onClick={() => { setResetFor(resetFor === user.id ? null : user.id); setResetPassword(""); }}>بازنشانی رمز</button></div>{resetFor === user.id && <div className="admin-reset-row"><input type="password" value={resetPassword} onChange={(event) => setResetPassword(event.target.value)} placeholder="رمز جدید، حداقل ۱۲ نویسه" minLength={12} /><button type="button" className="primary" disabled={resetPassword.length < 12 || resetUser.isPending} onClick={() => resetUser.mutate()}>ثبت</button></div>}</td>
                  </tr>;
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="admin-access-card">
        <div className="admin-section-heading">
          <div><span className="admin-section-kicker">اشتراک‌گذاری کنترل‌شده</span><h2>دسترسی کاربران به پروژه‌ها</h2></div>
          <span className="admin-section-icon">⌘</span>
        </div>
        <div className="admin-access-form">
          <label>انتخاب پروژه<select value={selectedProject} onChange={(event) => setSelectedProject(event.target.value ? Number(event.target.value) : "")}><option value="">یک پروژه انتخاب کنید</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name} · {project.capacity_m3_d.toLocaleString("fa-IR")} m³/d</option>)}</select></label>
          <label>انتخاب کاربر<select value={selectedUser} onChange={(event) => setSelectedUser(event.target.value ? Number(event.target.value) : "")} disabled={selectedProject === ""}><option value="">یک کاربر فعال انتخاب کنید</option>{availableUsers.map((user) => <option key={user.id} value={user.id}>{user.full_name} (@{user.username})</option>)}</select></label>
          <label>سطح دسترسی<select value={memberRole} onChange={(event) => setMemberRole(event.target.value as typeof memberRole)}><option value="editor">ویرایشگر — مشاهده و تغییر</option><option value="viewer">مشاهده‌گر — فقط خواندن</option></select></label>
          <button className="primary" type="button" disabled={selectedProject === "" || selectedUser === "" || setMember.isPending} onClick={() => setMember.mutate()}>اعطای دسترسی</button>
        </div>
        {selectedProject !== "" && <div className="admin-members-list"><div className="admin-members-heading"><strong>{selectedProjectData?.name}</strong><span>مالک: {selectedProjectData?.owner_username || "تعیین نشده"}</span></div>{membersQuery.isLoading ? <p className="admin-empty">در حال بارگذاری دسترسی‌ها…</p> : members.length === 0 ? <p className="admin-empty">هنوز دسترسی مشترکی برای این پروژه تعریف نشده است.</p> : members.map((member) => <div className="admin-member-row" key={member.user_id}><span><strong>{member.full_name}</strong><small>@{member.username}</small></span><span className={`admin-status ${member.role === "editor" ? "is-active" : "is-viewer"}`}>{member.role === "editor" ? "ویرایشگر" : "مشاهده‌گر"}</span><button type="button" className="admin-action" disabled={removeMember.isPending} onClick={() => removeMember.mutate(member.user_id)}>حذف دسترسی</button></div>)}</div>}
      </section>
      <section className="admin-users-card"><div className="admin-section-heading"><div><span className="admin-section-kicker">AUDIT TRAIL</span><h2>رویدادهای سامانه</h2></div></div><AuditList /></section>
      <p className="admin-footnote">حساب مدیر سامانه به همه پروژه‌ها دسترسی دارد. مهندسان فقط پروژه‌های متعلق به خود یا پروژه‌های اشتراک‌گذاری‌شده را می‌بینند. دسترسی مشاهده‌گر امکان تغییر یا اجرای محاسبات را نمی‌دهد.</p>
    </div>
  );
}
