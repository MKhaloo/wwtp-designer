import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api";
import { AUTH_UNAUTHORIZED_EVENT, clearAuthSession, getAuthSession, setAuthSession, type AuthSession } from "./auth";
import LoginPanel from "./components/LoginPanel";
import PasswordChangePanel from "./components/PasswordChangePanel";
import AdminUsersPage from "./pages/AdminUsersPage";
import ProjectListPage from "./pages/ProjectListPage";
import ProjectPage from "./pages/ProjectPage";

const roleLabels: Record<string, string> = {
  admin: "مدیر سامانه",
  engineer: "مهندس",
  viewer: "مشاهده‌گر",
};

export default function App() {
  const location = useLocation();
  const queryClient = useQueryClient();
  const isWorkspace = location.pathname.startsWith("/projects/");
  const [session, setSession] = useState<AuthSession | null>(() => getAuthSession());
  const [loginOpen, setLoginOpen] = useState(() => !getAuthSession());
  const [passwordChangeOpen, setPasswordChangeOpen] = useState(() => Boolean(getAuthSession()?.must_change_password));
  const [authNotice, setAuthNotice] = useState("");

  useEffect(() => {
    const openLogin = () => { setAuthNotice(""); setLoginOpen(true); };
    window.addEventListener("wwtp:open-login", openLogin);
    return () => window.removeEventListener("wwtp:open-login", openLogin);
  }, []);

  useEffect(() => {
    if (!session?.access_token) return;
    let mounted = true;
    api.me().then((profile) => {
      if (!mounted) return;
      const refreshed = { ...session, ...profile };
      setSession(refreshed);
      setAuthSession(refreshed);
      setPasswordChangeOpen(Boolean(profile.must_change_password));
    }).catch(() => {
      // The shared API client raises the unauthorized event when the session
      // is invalid; no additional local error state is needed here.
    });
    return () => { mounted = false; };
  }, [session?.access_token]);

  useEffect(() => {
    const handleUnauthorized = (event: Event) => {
      setSession(null);
      setPasswordChangeOpen(false);
      setAuthNotice((event as CustomEvent<string>).detail || "نشست شما منقضی شده است؛ دوباره وارد شوید.");
      setLoginOpen(true);
      queryClient.clear();
    };
    window.addEventListener(AUTH_UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(AUTH_UNAUTHORIZED_EVENT, handleUnauthorized);
  }, [queryClient]);

  function logout() {
    clearAuthSession();
    setSession(null);
    setPasswordChangeOpen(false);
    queryClient.clear();
  }

  const sessionControl = session ? (
    <div className="session-control authenticated">
      <span className="session-avatar">{session.full_name.trim().slice(0, 1)}</span>
      <span><b>{session.full_name}</b><small>{roleLabels[session.role] || session.role}</small></span>
      <button type="button" className="ghost-btn" onClick={logout}>خروج</button>
    </div>
  ) : (
    <button type="button" className="session-control local" onClick={() => { setAuthNotice(""); setLoginOpen(true); }}>
      <span><b>ورود به حساب کاربری</b><small>محیط مهندسی آنلاین</small></span>
    </button>
  );

  const primaryNavigation = (
    <nav className="topbar-navigation" aria-label="ناوبری اصلی">
      <Link to="/" className={location.pathname === "/" ? "active" : ""}>پروژه‌ها</Link>
      {session?.role === "admin" && <Link to="/admin/users" className={location.pathname.startsWith("/admin") ? "active" : ""}>مدیریت سامانه</Link>}
    </nav>
  );

  return (
    <div className={`app-shell ${isWorkspace ? "workspace-shell" : ""}`}>
      {!isWorkspace ? (
        <header className="topbar">
          <div className="brand-lockup">
            <Link to="/" className="brand-symbol" aria-label="WWTP Designer">W</Link>
            <div className="brand-block">
              <Link to="/" className="brand">WWTP Designer</Link>
              <span className="tagline">طراحی فرایندی · فلوشیت · شبکه · متره و برآورد</span>
            </div>
          </div>
          {primaryNavigation}
          {sessionControl}
        </header>
      ) : (
        <div className="workspace-session-bar">
          <Link to="/" className="workspace-home-link">← پروژه‌ها</Link>
          {session?.role === "admin" && <Link to="/admin/users" className="workspace-home-link">مدیریت سامانه</Link>}
          <span className="workspace-user-spacer" />
          {sessionControl}
        </div>
      )}
      <main className={isWorkspace ? "main workspace-main" : "main"}>
        <Routes>
          <Route path="/" element={<ProjectListPage isAuthenticated={Boolean(session)} isAdmin={session?.role === "admin"} canCreate={session?.role !== "viewer"} />} />
          <Route path="/projects/:id" element={<ProjectPage isAuthenticated={Boolean(session)} />} />
          <Route path="/admin/users" element={session?.role === "admin" ? <AdminUsersPage currentUsername={session.username} currentUserId={session.user_id ?? null} /> : <Navigate to="/" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      {loginOpen && (
        <LoginPanel
          notice={authNotice}
          onClose={() => setLoginOpen(false)}
          onLoggedIn={(nextSession) => {
            setSession(nextSession);
            setAuthNotice("");
            setLoginOpen(false);
            setPasswordChangeOpen(Boolean(nextSession.must_change_password));
            queryClient.invalidateQueries();
          }}
        />
      )}
      {passwordChangeOpen && session && (
        <PasswordChangePanel onComplete={(accessToken) => {
          const updated = { ...session, access_token: accessToken, must_change_password: false };
          setSession(updated);
          setAuthSession(updated);
          setPasswordChangeOpen(false);
          queryClient.invalidateQueries();
        }} />
      )}
    </div>
  );
}
