import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, download } from "./auth";
import { box } from "./ResourcePage";

const NAMES: Record<string, string> = { orders: "Buyurtma", deliveries: "Yetkazish", income: "Daromad", expenses: "Xarajat" };
const STATUSES = ["NEW", "PENDING", "ASSIGNED", "PICKUP", "IN_TRANSIT", "DELIVERED", "CANCELLED"];

function Choose({ label, path, show, onChange }: { label: string; path: string; show: (r: any) => string; onChange: (v: string) => void }) {
  const { data } = useQuery({ queryKey: ["options", path], queryFn: () => api(`${path}?page_size=100`) });
  return (
    <select aria-label={label} className={box} onChange={(e) => onChange(e.target.value)}>
      <option value="">{label}: hammasi</option>
      {data?.results.map((r: any) => <option key={r.id} value={r.id}>{show(r)}</option>)}
    </select>
  );
}

export default function Analytics({ money }: { money: boolean }) {
  const [filters, setFilters] = useState({ from: "", to: "", group: "day", status: "", driver: "", company: "" });
  const [error, setError] = useState("");
  const set = (k: string) => (v: string) => setFilters((f) => ({ ...f, [k]: v }));
  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
  const report = useQuery({ queryKey: ["report", query], queryFn: () => api(`/analytics/report/?${query}`) });
  const series: any[] = report.data?.series ?? [];
  const keys = money ? ["orders", "deliveries", "income", "expenses"] : ["orders", "deliveries"];
  const sum = (k: string) => series.reduce((n, r) => n + Number(r[k]), 0);
  const save = (type: string, as: string) => {
    setError("");
    download(`/analytics/export/?${query}&type=${type}&as=${as}`, `logix-${type}.${as}`).catch((e) => setError(e.message));
  };

  return (
    <section className="space-y-4">
      <h2 className="text-2xl font-bold">Analitika</h2>
      <div className="flex flex-wrap gap-2">
        {(["from", "to"] as const).map((k) => <input key={k} type="date" aria-label={k === "from" ? "Dan" : "Gacha"} className={box} onChange={(e) => set(k)(e.target.value)} />)}
        <select aria-label="Davr" className={box} onChange={(e) => set("group")(e.target.value)}>
          <option value="day">Kunlik</option><option value="week">Haftalik</option><option value="month">Oylik</option>
        </select>
        <select aria-label="Holat" className={box} onChange={(e) => set("status")(e.target.value)}>
          <option value="">Holat: hammasi</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <Choose label="Haydovchi" path="/drivers/" show={(r) => r.license_number} onChange={set("driver")} />
        
      </div>
      <p className="text-sm text-slate-500">Holat filtri faqat buyurtmalarga ta’sir qiladi.</p>
      {(report.error || error) && <p role="alert" className="text-red-500">{(report.error as Error)?.message ?? error}</p>}
      <div className="grid gap-3 grid-cols-2 lg:grid-cols-4">
        {keys.map((k) => <div key={k} className={box}><p className="text-sm">{NAMES[k]}</p><p className="text-2xl font-bold">{report.data ? sum(k).toLocaleString() : "…"}</p></div>)}
        {money && report.data && <div className={box}><p className="text-sm">Foyda</p><p className="text-2xl font-bold">{(sum("income") - sum("expenses")).toLocaleString()}</p></div>}
      </div>
      {report.data && series.length === 0 && <p>Bu davr uchun ma’lumot yo‘q.</p>}
      {series.length > 0 && keys.map((k) => {
        const max = Math.max(1, ...series.map((r) => Number(r[k])));
        return (
          <figure key={k} className={box}>
            <figcaption>{NAMES[k]}</figcaption>
            <div className="flex items-end gap-1 h-28 overflow-x-auto">
              {series.map((r) => <div key={r.period} title={`${r.period}: ${r[k]}`} className="min-w-3 flex-1 bg-blue-600 rounded-t" style={{ height: `${(Number(r[k]) / max) * 100}%` }} />)}
            </div>
          </figure>
        );
      })}
      {([["drivers", "Haydovchilar samaradorligi", "driver__license_number"], ["vehicles", "Transportdan foydalanish", "vehicle__plate_number"]] as const).map(([key, title, name]) => (
        <table key={key} className="w-full text-left text-sm">
          <caption className="text-left font-bold">{title}</caption>
          <thead><tr><th>Nomi</th><th>Jami</th><th>Yetkazilgan</th></tr></thead>
          <tbody>{report.data?.[key].map((r: any) => <tr key={r[name]}><td>{r[name]}</td><td>{r.total}</td><td>{r.delivered}</td></tr>)}</tbody>
        </table>
      ))}
      {money && (
        <div className="flex flex-wrap gap-2">
          {[["orders", "Buyurtmalar"], ["payments", "To‘lovlar"], ["expenses", "Xarajatlar"]].flatMap(([type, title]) =>
            ["csv", "pdf"].map((as) => <button key={type + as} className={box} onClick={() => save(type, as)}>{title} {as.toUpperCase()}</button>))}
        </div>
      )}
    </section>
  );
}
