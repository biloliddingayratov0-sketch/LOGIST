import * as SecureStore from "expo-secure-store";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

const API = process.env.EXPO_PUBLIC_API_URL;
const KEY = "logix_refresh";
export type User = { email: string; full_name: string };
type Auth = {
  user: User | null;
  ready: boolean;
  startError: string;
  restore: () => void;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  api: (path: string, body?: object, method?: string) => Promise<any>;
  forgot: (email: string) => Promise<void>;
};
const Context = createContext<Auth>(null!);
export const useAuth = () => useContext(Context);

async function request(path: string, body?: object, access?: string, method = body ? "POST" : "GET") {
  if (!API) throw new Error(".env faylida EXPO_PUBLIC_API_URL yo'q");
  let r: Response;
  try {
    r = await fetch(API + path, {
      method,
      headers: { "Content-Type": "application/json", ...(access ? { Authorization: `Bearer ${access}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Server bilan aloqa yo'q. Internetni tekshiring.");
  }
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (!r.ok) {
    const fields = data?.error?.fields;
    const message = data?.error?.message ?? (fields ? Object.values(fields).flat().join(" ") : `Xato: ${r.status}`);
    throw Object.assign(new Error(message), { status: r.status });
  }
  return data;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const [startError, setStartError] = useState("");
  const access = useRef("");
  const pending = useRef<Promise<void> | null>(null);

  const clear = useCallback(async () => {
    access.current = "";
    await SecureStore.deleteItemAsync(KEY);
    setUser(null);
  }, []);
  const save = useCallback(async (data: { access: string; refresh: string; user: User }) => {
    access.current = data.access;
    await SecureStore.setItemAsync(KEY, data.refresh);
    setUser(data.user);
  }, []);
  // Bir vaqtda faqat bitta refresh: token har safar almashadi.
  const renew = useCallback(() => {
    pending.current ??= (async () => {
      const refresh = await SecureStore.getItemAsync(KEY);
      if (!refresh) return clear();
      try {
        await save(await request("/auth/refresh/", { client: "driver", refresh }));
      } catch (error) {
        const status = (error as { status?: number }).status;
        if (status === 401 || status === 403) await clear();
        throw error;
      }
    })().finally(() => { pending.current = null; });
    return pending.current;
  }, [clear, save]);

  const restore = useCallback(() => {
    setReady(false);
    setStartError("");
    renew().catch((e: Error) => setStartError(e.message)).finally(() => setReady(true));
  }, [renew]);
  useEffect(restore, [restore]);

  const api = useCallback(async (path: string, body?: object, method?: string) => {
    try {
      return await request(path, body, access.current, method);
    } catch (error) {
      if ((error as { status?: number }).status !== 401) throw error;
      await renew();
      return request(path, body, access.current, method);
    }
  }, [renew]);

  const value: Auth = {
    user, ready, startError, restore, api,
    login: async (email, password) => save(await request("/auth/login/", { client: "driver", email: email.trim(), password })),
    logout: async () => {
      const refresh = await SecureStore.getItemAsync(KEY);
      await request("/auth/logout/", { client: "driver", refresh }).catch(() => {});
      await clear();
    },
    forgot: async (email) => { await request("/auth/password/reset/", { email: email.trim() }); },
  };
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
