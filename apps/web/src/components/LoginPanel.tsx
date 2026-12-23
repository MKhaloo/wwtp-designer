import { type FormEvent, useState } from "react";
import { api } from "../api";
import { setAuthSession, type AuthSession } from "../auth";

type Props = {
  notice?: string;
  onClose: () => void;
  onLoggedIn: (session: AuthSession) => void;
};

export default function LoginPanel({ notice, onClose, onLoggedIn }: Props) {
  const [username, setUsername] = useState("engineer");
  const [password, setPassword] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const session = await api.login(username.trim(), password);
      setAuthSession(session);
      onLoggedIn(session);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "ورود انجام نشد.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="basis-backdrop auth-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="login-panel" role="dialog" aria-modal="true" aria-labelledby="login-title">
        <div className="login-mark" aria-hidden="true">NWW</div>
        <div>
          <span className="eyebrow">Engineering workspace</span>
          <h2 id="login-title">ورود به محیط مهندسی</h2>
          <p className="muted">توکن نشست به همه درخواست‌های API افزوده می‌شود و فقط در همین مرورگر نگه‌داری خواهد شد.</p>
        </div>
        {notice && <div className="operation-message error" role="alert">{notice}</div>}
        <form className="login-form" onSubmit={submit}>
          <label>
            نام کاربری
            <input autoFocus autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required />
          </label>
          <label>
            رمز عبور
            <input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required />
          </label>
          {error && <p className="field-error" role="alert">{error}</p>}
          <div className="basis-actions">
            <button type="button" onClick={onClose}>بستن پنجره</button>
            <button type="submit" className="primary" disabled={pending || !username.trim() || !password}>
              {pending ? "در حال احراز هویت…" : "ورود امن"}
            </button>
          </div>
        </form>
        <small className="local-mode-note">حساب‌های نمونه فقط در توسعه محلی فعال‌اند؛ در محیط production ورود تا اتصال سامانه احراز هویت سازمانی غیرفعال است.</small>
      </section>
    </div>
  );
}
