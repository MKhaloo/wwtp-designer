export type AuthSession = {
  access_token: string;
  token_type: string;
  user_id: number | null;
  username: string;
  email?: string | null;
  role: "admin" | "engineer" | "viewer" | string;
  full_name: string;
  must_change_password: boolean;
};

export const AUTH_STORAGE_KEY = "nww.auth.session.v1";
export const AUTH_UNAUTHORIZED_EVENT = "nww:unauthorized";

export function getAuthSession(): AuthSession | null {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const session = JSON.parse(raw) as Partial<AuthSession>;
    return session.access_token && session.username ? session as AuthSession : null;
  } catch {
    return null;
  }
}

export function setAuthSession(session: AuthSession): void {
  localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
}

export function clearAuthSession(): void {
  localStorage.removeItem(AUTH_STORAGE_KEY);
}

export function notifyUnauthorized(message: string): void {
  window.dispatchEvent(new CustomEvent(AUTH_UNAUTHORIZED_EVENT, { detail: message }));
}
