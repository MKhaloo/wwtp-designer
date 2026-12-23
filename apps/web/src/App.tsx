import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AUTH_UNAUTHORIZED_EVENT, clearAuthSession, getAuthSession, type AuthSession } from "./auth";
import LoginPanel from "./components/LoginPanel";
import ProjectListPage from "./pages/ProjectListPage";
import ProjectPage from "./pages/ProjectPage";

export default function App() {
  const location = useLocation();
  const queryClient = useQueryClient();
  const isWorkspace = location.pathname.startsWith("/projects/");
  const [session, setSession] = useState<AuthSession | null>(() => getAuthSession());
  const [loginOpen, setLoginOpen] = useState(() => !getAuthSession());
  const [authNotice, setAuthNotice] = useState("");

  useEffect(() => {
    const handleUnauthorized = (event: Event) => {
      setSession(null);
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
    queryClient.clear();
  }

  const sessionControl = session ? (
    <div className="session-control authenticated">
      <span><b>{session.full_name}</b><small>{session.role}</small></span>
      <button type="button" className="ghost-btn" onClick={logout}>خروج</button>
    </div>
  ) : (
    <button type="button" className="session-control local" onClick={() => { setAuthNotice(""); setLoginOpen(true); }}>
      <span><b>ورود به حساب کاربری</b><small>محیط مهندسی آنلاین</small></span>
    </button>
  );

  return (
    <div className={`app-shell ${isWorkspace ? "workspace-shell" : ""}`}>
      {!isWorkspace && (
        <header className="topbar">
          <div className="brand-block">
            <Link to="/" className="brand">
              WWTP Designer
            </Link>
            <span className="tagline">طراحی فرایندی · فلو شیت · شبکه · متره</span>
          </div>
          {sessionControl}
        </header>
      )}
      {isWorkspace && <div className="workspace-session-bar">{sessionControl}</div>}
      <main className={isWorkspace ? "main workspace-main" : "main"}>
        <Routes>
          <Route path="/" element={<ProjectListPage isAuthenticated={Boolean(session)} />} />
          <Route path="/projects/:id" element={<ProjectPage isAuthenticated={Boolean(session)} />} />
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
            queryClient.invalidateQueries();
          }}
        />
      )}
    </div>
  );
}
