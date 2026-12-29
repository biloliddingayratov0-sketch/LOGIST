import { useEffect, useState, type FormEvent } from "react";
import { Route, Routes, useSearchParams } from "react-router-dom";
import { api, login, logout, restore, setOnExpired, type User } from "./auth";
import Layout from "./Layout";
import { queryClient } from "./query";

const input = "w-full rounded-lg bg-slate-800 text-slate-100 px-3 py-2";
const button = "w-full text-white rounded-lg bg-blue-600 px-4 py-2 disabled:opacity-50";

function Form({ fields, label, onSubmit }: { fields: [string, string, string][]; label: string; onSubmit: (v: Record<string, string>) => Promise<string | void> }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true);
    setMessage("");
    try {
      setMessage((await onSubmit(Object.fromEntries(new FormData(form)) as Record<string, string>)) ?? "");
    } catch (error) {
      setMessage((error as Error).message);
    }
    setBusy(false);
  }
  return (
    <form onSubmit={submit} className="w-full max-w-sm space-y-3">
      {fields.map(([name, type, text]) => <input key={name} name={name} type={type} placeholder={text} required className={input} />)}
      <button disabled={busy} className={button}>{label}</button>
      {message && <p role="alert" className="text-center text-amber-300">{message}</p>}
    </form>
  );
}

const Shell = ({ children }: { children: React.ReactNode }) => (
  <main className="min-h-screen flex flex-col items-center justify-center gap-4 bg-slate-950 text-slate-100 p-6">
    <h1 className="text-3xl font-bold text-blue-400">LOGIX · Director Panel</h1>
    {children}
  </main>
);

function ResetPassword() {
  const [params] = useSearchParams();
  return (
    <Shell>
      <Form fields={[["password", "password", "Yangi parol (kamida 8 belgi)"]]} label="Parolni saqlash"
        onSubmit={async (v) => {
          await api("/auth/password/reset/confirm/", { ...v, uid: params.get("uid"), token: params.get("token") });
          return "Parol saqlandi. Endi kirishingiz mumkin.";
        }} />
      <a href="/" className="underline">Kirish sahifasi</a>
    </Shell>
  );
}

type Session = { id: number; created_at: string };

function Account() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [message, setMessage] = useState("");
  const load = () => api("/auth/sessions/").then(setSessions).catch((e: Error) => setMessage(e.message));
  useEffect(() => { load(); }, []);
  async function call(path: string, method: "POST" | "DELETE", done: string) {
    try {
      await api(path, method === "POST" ? {} : undefined, method);
      setMessage(done);
      load();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  return (
    <section className="w-full max-w-sm space-y-2">
      <button onClick={() => call("/auth/email/verify/", "POST", "Tasdiqlanmagan bo'lsa, havola yuborildi.")} className="underline">Emailni tasdiqlash</button>
      <button onClick={() => api("/telegram/code/", {}).then((r) => setMessage(`Botga 5 daqiqa ichida yuboring: /start ${r.code}`)).catch((e: Error) => setMessage(e.message))} className="underline block">Telegramni ulash</button>
      <h2 className="font-bold">Faol sessiyalar</h2>
      {sessions.map((s) => (
        <p key={s.id} className="flex justify-between">
          <span>{new Date(s.created_at).toLocaleString()}</span>
          <button onClick={() => call(`/auth/sessions/${s.id}/`, "DELETE", "Sessiya yopildi.")} className="text-red-400">Yopish</button>
        </p>
      ))}
      <p role="status">{message}</p>
    </section>
  );
}

function VerifyEmail() {
  const [params] = useSearchParams();
  return (
    <Shell>
      <Form fields={[]} label="Emailni tasdiqlash" onSubmit={async () => {
        await api("/auth/email/verify/confirm/", { uid: params.get("uid"), token: params.get("token") });
        return "Email tasdiqlandi.";
      }} />
      <a href="/" className="underline">Bosh sahifa</a>
    </Shell>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [forgot, setForgot] = useState(false);
  useEffect(() => {
    setOnExpired(() => setUser(null));
    restore().then(setUser).catch(() => setUser(null));
  }, []);

  const home = user === undefined ? (
    <Shell><p>Yuklanmoqda...</p></Shell>
  ) : user === null ? (
    <Shell>
      {forgot ? (
        <Form key="forgot" fields={[["email", "email", "Email"]]} label="Havola yuborish"
          onSubmit={async (v) => { await api("/auth/password/reset/", v); return "Email mavjud bo'lsa, havola yuborildi."; }} />
      ) : (
        <Form key="login" fields={[["email", "email", "Email"], ["password", "password", "Parol"]]} label="Kirish"
          onSubmit={async (v) => { setUser(await login(v.email, v.password)); }} />
      )}
      <button onClick={() => setForgot(!forgot)} className="underline">{forgot ? "Orqaga" : "Parolni unutdim"}</button>
    </Shell>
  ) : (
    <Layout user={user} onLogout={() => logout().finally(() => { queryClient.clear(); setUser(null); })}
      settings={<>
        <Account />
        <Form fields={[["old_password", "password", "Joriy parol"], ["password", "password", "Yangi parol"]]} label="Parolni almashtirish"
          onSubmit={async (v) => { await api("/auth/password/change/", v); await logout(); setUser(null); }} />
      </>} />
  );

  return (
    <Routes>
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/verify-email" element={<VerifyEmail />} />
      <Route path="*" element={home} />
    </Routes>
  );
}
