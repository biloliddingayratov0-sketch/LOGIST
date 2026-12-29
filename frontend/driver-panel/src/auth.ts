const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";
export const CLIENT = "driver-web";
export type User = { id: number; email: string; full_name: string; role: string };

let access = "";
export const getAccess = () => access;
export let onExpired = () => {};
export const setOnExpired = (fn: () => void) => { onExpired = fn; };

async function send(path: string, body?: object, method = body ? "POST" : "GET"): Promise<Response> {
  return fetch(API + path, {
    method,
    credentials: "include",
    headers: { "Content-Type": "application/json", "X-Logix": "1", ...(access ? { Authorization: `Bearer ${access}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
}

async function fail(r: Response): Promise<never> {
  const data = await r.json().catch(() => null);
  const fields = data?.error?.fields;
  throw new Error(data?.error?.message ?? (fields ? Object.values(fields).flat().join(" ") : `Xato: ${r.status}`));
}

// navigator.locks: bir nechta tab bir vaqtda refresh tokenni ishlatib yubormasin.
let pending: Promise<User | null> | null = null;
export function restore(): Promise<User | null> {
  pending ??= navigator.locks
    .request(`refresh-${CLIENT}`, async () => {
      access = "";
      const r = await send("/auth/refresh/", { client: CLIENT });
      if (!r.ok) return null;
      const data = await r.json();
      access = data.access;
      return data.user as User;
    })
    .finally(() => { pending = null; });
  return pending;
}

export async function api(path: string, body?: object, method?: string) {
  let r = await send(path, body, method);
  if (r.status === 401 && access) {
    if (await restore()) r = await send(path, body, method);
    else onExpired();
  }
  if (!r.ok) await fail(r);
  return r.status === 204 ? null : r.json();
}

export async function download(path: string, filename: string) {
  await api("/auth/me/"); // token yangi bo'lsin
  const r = await send(path);
  if (!r.ok) await fail(r);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await r.blob());
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

export async function sendCode(mode: "login" | "register", email: string, password: string): Promise<boolean> {
  access = "";
  const r = await send(`/auth/code/${mode}/`, { email, password, client: CLIENT });
  if (!r.ok) await fail(r);
  return (await r.json()).sent;
}

export async function login(email: string, code: string): Promise<User> {
  access = "";
  const r = await send("/auth/code/verify/", { email, code, client: CLIENT });
  if (!r.ok) await fail(r);
  const data = await r.json();
  access = data.access;
  return data.user;
}

export async function logout() {
  await send("/auth/logout/", { client: CLIENT });
  access = "";
}

export async function socialLogin(provider: "google" | "facebook", token: string): Promise<User> {
  access = "";
  const r = await send("/auth/social/", { provider, token, client: CLIENT });
  if (!r.ok) await fail(r);
  const data = await r.json();
  access = data.access;
  return data.user;
}

export async function resetPassword(email: string): Promise<void> {
  const r = await send("/auth/password/reset/", { email });
  if (!r.ok) await fail(r);
}
