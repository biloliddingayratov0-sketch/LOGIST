import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { api, type User } from "./auth";
import Icon from "./Icon";
import LiveMap, { useLive } from "./LiveMap";
import Analytics from "./Analytics";
import ResourcePage, { box } from "./ResourcePage";
import { resources, type Row } from "./resources";
import Status from "./Status";

function Card({ title, path }: { title: string; path: string }) {
  const { data, isError } = useQuery({ queryKey: ["list", path, "count"], queryFn: () => api(`${path}?page_size=1`) });
  return <div className={box}><p className="text-sm text-slate-500">{title}</p><p className="text-3xl font-bold">{isError ? "Xato" : data?.count ?? "…"}</p></div>;
}

const Dashboard = () => (
  <section className="space-y-4">
    <h2 className="text-2xl font-bold">Dashboard</h2>
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {["companies", "drivers", "vehicles", "orders"].map((k) => {
        const r = resources.find((x) => x.key === k)!;
        return <Card key={k} title={r.title} path={r.path} />;
      })}
    </div>
    <Status />
  </section>
);

function Notifications() {
  const client = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["notifications"], queryFn: () => api("/notifications/") });
  if (error) return <p role="alert">{(error as Error).message}</p>;
  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-bold">Bildirishnomalar</h2>
      <button className={box} onClick={() => api("/notifications/read-all/", {}).then(() => client.invalidateQueries({ queryKey: ["notifications"] }))}>Barchasini o‘qilgan qilish</button>
      <form className="flex gap-2" onSubmit={(e) => {
        e.preventDefault();
        const form = e.currentTarget;
        if (!window.confirm("Xabar barcha kompaniya foydalanuvchilariga yuborilsinmi?")) return;
        api("/notifications/broadcast/", Object.fromEntries(new FormData(form))).then((r) => { form.reset(); window.alert(`Yuborildi: ${r.sent}`); }).catch((x) => window.alert(x.message));
      }}>
        <input name="message" required maxLength={300} placeholder="Tizim xabari" className={`${box} flex-1`} />
        <button className={box}>Yuborish</button>
      </form>
      {data?.results.length === 0 && <p>Bildirishnoma yo‘q.</p>}
      {data?.results.map((n: Row) => (
        <p key={n.id} className={`${box} flex justify-between`}>
          {n.message}
          {!n.is_read && <button className="text-blue-500" onClick={() => api(`/notifications/${n.id}/`, { is_read: true }, "PATCH").then(() => client.invalidateQueries({ queryKey: ["notifications"] }))}>O‘qildi</button>}
        </p>
      ))}
    </section>
  );
}

export default function Layout({ user, settings, onLogout }: { user: User; settings: ReactNode; onLogout: () => void }) {
  const [dark, setDark] = useState(() => localStorage.getItem("theme") !== "light");
  const [open, setOpen] = useState(false);
  const online = useLive();
  const unread = useQuery({ queryKey: ["notifications", "unread"], queryFn: () => api("/notifications/unread-count/"), refetchInterval: 30000 }).data?.count;
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  const links = [["/", "Dashboard"], ...resources.map((r) => [`/${r.key}`, r.title]), ["/analytics", "Analitika"], ["/notifications", "Bildirishnomalar"], ["/settings", "Sozlamalar"]];

  return (
    <div className="min-h-screen md:flex bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <aside className={`${open ? "block" : "hidden"} md:block md:w-60 bg-[#0b1736] text-slate-200 p-4 space-y-1`}>
        <p className="text-xl font-bold text-blue-400 mb-3">LOGIX PRO</p>
        {links.map(([to, title]) => (
          <NavLink key={to} to={to} end onClick={() => setOpen(false)} className={({ isActive }) => `block rounded px-3 py-2 ${isActive ? "bg-blue-600" : ""}`}><Icon name={to} />{title}{to === "/notifications" && unread > 0 ? ` (${unread})` : ""}</NavLink>
        ))}
      </aside>
      <div className="flex-1 min-w-0">
        <header className="flex items-center gap-3 border-b border-slate-200 dark:border-slate-800 p-3">
          <button className={`${box} md:hidden`} onClick={() => setOpen(!open)}>Menyu</button>
          <span className="mr-auto text-sm">{user.full_name || user.email}</span>
          <span className="badge live" data-on={String(!!online)}>{online ? "Jonli" : "Ulanmoqda"}</span>
          <button className={box} onClick={() => setDark(!dark)}>{dark ? "Yorug‘" : "Tungi"}</button>
          <button className={box} onClick={onLogout}>Chiqish</button>
        </header>
        <main className="p-4">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            {resources.filter((r) => r.key !== "tracking").map((r) => <Route key={r.key} path={`/${r.key}`} element={<ResourcePage key={r.key} resource={r} />} />)}
            <Route path="/tracking" element={<LiveMap online={online} />} />
            <Route path="/analytics" element={<Analytics money />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/settings" element={<section className="space-y-4 max-w-sm"><h2 className="text-2xl font-bold">Sozlamalar</h2>{settings}</section>} />
            <Route path="*" element={<p>Sahifa topilmadi.</p>} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
