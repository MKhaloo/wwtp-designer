import { type FormEvent, useState } from "react";
import { api } from "../api";

type Props = { onComplete: (accessToken: string) => void };

export default function PasswordChangePanel({ onComplete }: Props) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (newPassword !== confirmPassword) {
      setError("تکرار رمز جدید با رمز انتخاب‌شده یکسان نیست.");
      return;
    }
    if (newPassword.length < 12) {
      setError("رمز جدید باید حداقل ۱۲ نویسه داشته باشد.");
      return;
    }
    setPending(true);
    try {
      const result = await api.changePassword(currentPassword, newPassword);
      setDone(true);
      window.setTimeout(() => onComplete(result.access_token), 500);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تغییر رمز انجام نشد.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="basis-backdrop auth-backdrop" role="presentation">
      <section className="login-panel password-change-panel" role="dialog" aria-modal="true" aria-labelledby="password-change-title">
        <div className="login-mark" aria-hidden="true">SEC</div>
        <div><span className="eyebrow">Account security</span><h2 id="password-change-title">تعیین رمز عبور جدید</h2><p className="muted">برای تکمیل فعال‌سازی حساب، رمز اولیه را با یک رمز شخصی و قوی جایگزین کنید.</p></div>
        {done ? <div className="admin-notice success">رمز عبور با موفقیت تغییر کرد.</div> : <form className="login-form" onSubmit={submit}>
          <label>رمز فعلی<input type="password" autoComplete="current-password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} required /></label>
          <label>رمز جدید<input type="password" autoComplete="new-password" minLength={12} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required /></label>
          <label>تکرار رمز جدید<input type="password" autoComplete="new-password" minLength={12} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required /></label>
          <small className="admin-footnote">حداقل ۱۲ نویسه؛ بهتر است از حروف بزرگ و کوچک، عدد و نماد استفاده کنید.</small>
          {error && <p className="field-error" role="alert">{error}</p>}
          <button type="submit" className="primary" disabled={pending || !currentPassword || newPassword.length < 12 || !confirmPassword}>{pending ? "در حال ذخیره…" : "تغییر رمز و ادامه"}</button>
        </form>}
      </section>
    </div>
  );
}
