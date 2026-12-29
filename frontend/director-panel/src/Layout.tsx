import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode, type CSSProperties } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { api, type User } from "./auth";
import Icon from "./Icon";
import LiveMap, { useLive } from "./LiveMap";
import Analytics from "./Analytics";
import ResourcePage, { box, UZ } from "./ResourcePage";
import { resources, type Row } from "./resources";

const LOOK: Record<string, [string, string]> = {
  "Jami buyurtma": ["orders", "#13808f"], "Aktiv buyurtma": ["orders", "var(--warn)"], "Yakunlangan": ["orders", "var(--ok)"],
  "Aktiv yetkazish": ["truck", "var(--info)"], "Haydovchilar": ["drivers", "#13808f"], "Band transport": ["truck", "var(--warn)"],
  "Daromad": ["money", "var(--ok)"], "Xarajat": ["money", "var(--bad)"], "Farq": ["analytics", "var(--info)"],
};
const card = (title: string, value: unknown) => (
  <div key={title} className="kpi" style={{ "--tone": LOOK[title]?.[1] } as CSSProperties}>
    <p>{title}<Icon name={LOOK[title]?.[0]} /></p>
    <p>{String(value)}</p>
  </div>
);
const money = (v: unknown) => Number(v).toLocaleString();

function Report({ dated }: { dated?: boolean }) {
  const [range, setRange] = useState({ from: "", to: "" });
  const query = new URLSearchParams(Object.entries(range).filter(([, v]) => v)).toString();
  const { data, error } = useQuery({ queryKey: ["analytics", query], queryFn: () => api(`/analytics/summary/?${query}`) });
  const count = (...s: string[]) => data.orders.filter((o: Row) => !s.length || s.includes(o.status)).reduce((n: number, o: Row) => n + o.count, 0);
  return (
    <section className="space-y-4">
      <h2 className="text-2xl font-bold">{dated ? "Analitika" : "Kompaniya dashboardi"}</h2>
      {dated && (
        <div className="flex flex-wrap gap-3">
          {(["from", "to"] as const).map((k) => (
            <label key={k} className="text-sm">{k === "from" ? "Dan " : "Gacha "}
              <input type="date" className={box} value={range[k]} onChange={(e) => setRange({ ...range, [k]: e.target.value })} />
            </label>
          ))}
        </div>
      )}
      {error ? <p role="alert" className="text-red-500">{(error as Error).message}</p> : !data ? <div className="skeleton" role="status" aria-label="Yuklanmoqda" /> : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[card("Jami buyurtma", count()), card("Aktiv buyurtma", count("NEW", "PENDING", "ASSIGNED", "PICKUP", "IN_TRANSIT")), card("Yakunlangan", count("DELIVERED")),
              card("Aktiv yetkazish", data.active_deliveries), card("Haydovchilar", data.drivers),
              card("Band transport", `${data.busy_vehicles} / ${data.vehicles}`),
              ...(data.income === undefined ? [] : [card("Daromad", money(data.income)), card("Xarajat", money(data.expenses)), card("Farq", money(data.income - data.expenses))])]}
          </div>
          <div className={`${box} space-y-3`}>
            <h3 className="font-bold">Buyurtmalar holati</h3>
            {data.orders.length === 0 && <p>Buyurtma yo‘q.</p>}
            {data.orders.map((o: Row) => (
              <div key={o.status} className="flex items-center gap-3 text-sm">
                <span className="w-32"><span className="badge" data-s={o.status}>{UZ[o.status] ?? o.status}</span></span>
                <div className="h-3 flex-1 rounded-full bg-slate-500/20"><div className="h-3 rounded-full bg-blue-500 transition-[width] duration-200" style={{ width: `${(o.count / count()) * 100}%` }} /></div>
                <b>{o.count}</b>
              </div>
            ))}
          </div>
          <h3 className="font-bold">Haydovchilar samaradorligi</h3>
          {data.performance.length === 0 && <p>Yetkazilgan buyurtma yo‘q.</p>}
          {data.performance.map((p: Row) => (
            <p key={p.driver__license_number} className={`${box} flex justify-between`}><span>{p.driver__user__email}</span><b>{p.delivered}</b></p>
          ))}
        </>
      )}
    </section>
  );
}

function CompanySettings({ readOnly }: { readOnly: boolean }) {
  const client = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["company"], queryFn: () => api("/companies/") });
  const save = useMutation({
    mutationFn: (body: object) => api(`/companies/${data.results[0].id}/`, body, "PATCH"),
    onSuccess: () => client.invalidateQueries({ queryKey: ["company"] }),
  });
  if (error) return <p role="alert">{(error as Error).message}</p>;
  if (!data) return <div className="skeleton" role="status" aria-label="Yuklanmoqda" />;
  const company = data.results[0];
  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); save.mutate(Object.fromEntries(new FormData(e.currentTarget))); }}>
      {[["name", "Kompaniya nomi"], ["phone", "Telefon"], ["address", "Manzil"]].map(([n, label]) => (
        <label key={n} className="grid gap-1 text-sm">{label}
          <input name={n} defaultValue={company[n]} readOnly={readOnly} required={n === "name"} className={box} />
        </label>
      ))}
      {!readOnly && <button disabled={save.isPending} className="rounded-lg bg-blue-600 px-4 py-2 text-white">Saqlash</button>}
      {save.isSuccess && <p role="status" className="text-green-500">Saqlandi.</p>}
      {save.error && <p role="alert" className="text-red-500">{(save.error as Error).message}</p>}
    </form>
  );
}

function Notifications() {
  const client = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["notifications"], queryFn: () => api("/notifications/") });
  if (error) return <p role="alert">{(error as Error).message}</p>;
  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-bold">Bildirishnomalar</h2>
      <button className={box} onClick={() => api("/notifications/read-all/", {}).then(() => client.invalidateQueries({ queryKey: ["notifications"] }))}>Barchasini o‘qilgan qilish</button>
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
  const director = user.role === "DIRECTOR";
  const pages = resources.filter((r) => director || !["dispatchers", "driver-users", "payments", "expenses"].includes(r.key))
    // Dispetcher haydovchi hisoblarini ko'ra olmaydi, shuning uchun haydovchilar unga faqat o'qishga.
    .map((r) => (!director && r.key === "drivers" ? { ...r, fields: undefined, edit: false, archive: false } : r));
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  const links = [["/", "Dashboard"], ...pages.map((r) => [`/${r.key}`, r.title]), ["/analytics", "Analitika"], ["/notifications", "Bildirishnomalar"], ["/settings", "Kompaniya sozlamalari"]];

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
            <Route path="/" element={<Report />} />
            {pages.filter((r) => r.key !== "tracking").map((r) => <Route key={r.key} path={`/${r.key}`} element={<ResourcePage key={r.key} resource={r} />} />)}
            <Route path="/tracking" element={<LiveMap online={online} />} />
            <Route path="/analytics" element={<Analytics money={director} />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/settings" element={<section className="space-y-4 max-w-sm"><h2 className="text-2xl font-bold">Kompaniya sozlamalari</h2><CompanySettings readOnly={!director} /><h2 className="text-xl font-bold">Hisob</h2>{settings}</section>} />
            <Route path="*" element={<p>Sahifa topilmadi.</p>} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
