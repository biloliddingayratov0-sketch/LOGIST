import Recommend from "./Recommend";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "./auth";
import type { Field, Resource, Row } from "./resources";

export const box = "rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2";
const primary = "rounded-lg bg-blue-600 px-4 py-2 text-white disabled:opacity-50";
const NEXT: Record<string, string[]> = { ASSIGNED: ["PICKED_UP", "CANCELLED"], PICKED_UP: ["IN_TRANSIT", "CANCELLED"], IN_TRANSIT: ["DELIVERED", "CANCELLED"] };

// Server UTC qaytaradi; input mahalliy vaqtni kutadi.
const toLocal = (v?: string) => (v ? new Date(new Date(v).getTime() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16) : "");

function Select({ field, value }: { field: Field; value?: unknown }) {
  const source = field.source!;
  const url = `${source.path}${source.path.includes("?") ? "&" : "?"}page_size=100`;
  const { data, error } = useQuery({ queryKey: ["options", url], queryFn: () => api(url) });
  if (error) return <p className="text-red-500">{(error as Error).message}</p>;
  if (!data) return <div className="skeleton" role="status" aria-label="Yuklanmoqda" />;
  return (
    <select name={field.name} required={!field.optional} defaultValue={String(value ?? "")} className={box}>
      <option value="">— tanlang —</option>
      {data.results.map((r: Row) => <option key={r.id} value={r.id}>{source.label(r)}</option>)}
    </select>
  );
}

export const UZ: Record<string, string> = {
  email: "Email", full_name: "Ism", email_verified: "Tasdiqlangan", is_active: "Faol", user_label: "Hisob", license_number: "Guvohnoma",
  phone: "Telefon", plate_number: "Davlat raqami", model: "Model", capacity_kg: "Sig‘im (kg)", number: "Raqam", customer_name: "Mijoz",
  destination_address: "Manzil", weight_kg: "Og‘irlik (kg)", status: "Holat", order_label: "Buyurtma", driver_label: "Haydovchi",
  vehicle_label: "Transport", delivery: "Yetkazish", distance_km: "Masofa (km)", latitude: "Kenglik", longitude: "Uzunlik",
  recorded_at: "Vaqt", amount: "Summa", paid_on: "Sana", category: "Turi", spent_on: "Sana",
  NEW: "Yangi", ASSIGNED: "Biriktirilgan", PICKED_UP: "Olib ketildi", IN_TRANSIT: "Yo‘lda", DELIVERED: "Yetkazildi",
  PENDING: "Kutilmoqda", PICKUP: "Yuk olinmoqda", price: "Narx", deadline: "Muddat", kind: "Turi", expires_on: "Amal muddati", done_on: "Sana", description: "Tavsif", cost: "Narx", CANCELLED: "Bekor qilingan",
};
const show = (v: unknown) => (typeof v === "boolean" ? (v ? "Ha" : "Yo‘q") : UZ[String(v)] ?? String(v ?? "—"));

export default function ResourcePage({ resource }: { resource: Resource }) {
  const client = useQueryClient();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState<Row | "new" | null>(null);
  const [done, setDone] = useState("");

  const params = new URLSearchParams({ page: String(page), ...(search && { search }), ...resource.fixed });
  const list = useQuery({
    queryKey: ["list", resource.path, params.toString()],
    queryFn: () => api(`${resource.path}?${params}`),
    placeholderData: keepPreviousData,
  });
  const action = useMutation({
    mutationFn: (a: { path: string; method: string; body?: object }) => api(a.path, a.body, a.method),
    onSuccess: () => {
      setEditing(null);
      setDone("Saqlandi.");
      client.invalidateQueries();
    },
  });
  const run = (path: string, method: string, body?: object, question?: string) => {

    if (question && !window.confirm(question)) return;
    setDone("");
    action.mutate({ path, method, body });
  };

  const fields = (resource.fields ?? []).filter((f) => editing === "new" || !f.createOnly);
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const body: Record<string, unknown> = { ...Object.fromEntries(new FormData(e.currentTarget)), ...(editing === "new" && resource.fixed) };
    for (const f of fields) {
      if (f.optional && (f.source || f.type === "date" || f.type === "datetime-local" || f.type === "number") && !body[f.name]) body[f.name] = null;
    }
    if (editing === "new") run(resource.path, "POST", body);
    else if (editing) run(`${resource.path}${editing.id}/`, "PATCH", body);
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-2xl font-bold mr-auto">{resource.title}</h2>
        {resource.search && <input aria-label="Qidirish" placeholder="Qidirish..." className={box} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />}
        {resource.fields && <button className={primary} onClick={() => { action.reset(); setEditing("new"); }}>Qo‘shish</button>}
      </div>
      {action.error && <p role="alert" className="text-red-500">{(action.error as Error).message}</p>}
      {done && <p role="status" className="text-green-500">{done}</p>}
      {editing && (
        <form key={editing === "new" ? "new" : editing.id} onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
          {fields.map((f) => (
            <label key={f.name} className="grid gap-1 text-sm">
              {f.label}
              {f.options ? (
                <select name={f.name} className={box} defaultValue={String(editing === "new" ? f.options[0] : editing[f.name])}>
                  {f.options.map((o) => <option key={o} value={o}>{o === "true" ? "Ha" : o === "false" ? "Yo‘q" : o}</option>)}
                </select>
              ) : f.source ? <Select field={f} value={editing === "new" ? "" : editing[f.name]} /> : (
                <input name={f.name} type={f.type ?? "text"} step="any" className={box}
                  required={!f.optional && !["full_name", "phone", "address"].includes(f.name)}
                  defaultValue={editing === "new" ? "" : f.type === "datetime-local" ? toLocal(editing[f.name]) : editing[f.name]} />
              )}
            </label>
          ))}
          <div className="flex gap-2 sm:col-span-2">
            <button className={primary} disabled={action.isPending}>Saqlash</button>
            <button type="button" className={box} onClick={() => setEditing(null)}>Bekor qilish</button>
          </div>
        </form>
      )}
      {list.isPending ? <div className="skeleton" role="status" aria-label="Yuklanmoqda" /> : list.isError ? (
        <p role="alert" className="text-red-500">{(list.error as Error).message} <button className="underline" onClick={() => list.refetch()}>Qayta urinish</button></p>
      ) : list.data.results.length === 0 ? <p className="text-slate-500">Ma’lumot yo‘q.</p> : (
        <>
          <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
            <table className="w-full text-sm text-left">
              <thead><tr>{resource.columns.map((c) => <th key={c} className="p-3">{UZ[c] ?? c}</th>)}<th /></tr></thead>
              <tbody>
                {list.data.results.map((row: Row) => (
                  <tr key={row.id} className="border-t border-slate-200 dark:border-slate-800">
                    {resource.columns.map((c) => <td key={c} className="p-3">{/^[A-Z_]{3,}$/.test(String(row[c])) ? <span className="badge" data-s={String(row[c])}>{show(row[c])}</span> : show(row[c])}</td>)}
                    <td className="p-3 flex gap-3 justify-end whitespace-nowrap">
                      {resource.edit && <button className="text-blue-500" onClick={() => { action.reset(); setEditing(row); }}>Tahrirlash</button>}
                      {resource.toggle && (
                        <button className="text-amber-500" disabled={action.isPending}
                          onClick={() => run(`${resource.path}${row.id}/`, "PATCH", { [resource.toggle!]: !row[resource.toggle!] }, "Holatni o‘zgartirasizmi?")}>
                          {row[resource.toggle] ? "O‘chirib qo‘yish" : "Yoqish"}
                        </button>
                      )}
                      {resource.archive && <button className="text-red-500" disabled={action.isPending} onClick={() => run(`${resource.path}${row.id}/`, "DELETE", undefined, "Arxivlansinmi?")}>Arxivlash</button>}
                      {resource.key === "orders" && ["NEW", "PENDING"].includes(row.status) && <Recommend order={row.id} />}
                      {resource.key === "orders" && ({ NEW: ["PENDING", "CANCELLED"], PENDING: ["CANCELLED"] } as Record<string, string[]>)[row.status]?.map((s) => (
                        <button key={s} className="text-blue-500" disabled={action.isPending} onClick={() => run(`${resource.path}${row.id}/status/`, "POST", { status: s }, "Holat o‘zgarsinmi?")}>{s === "PENDING" ? "Kutishga" : "Bekor qilish"}</button>
                      ))}
                      {resource.key === "deliveries" && NEXT[row.status]?.map((s) => (
                        <button key={s} className="text-blue-500" disabled={action.isPending} onClick={() => run(`${resource.path}${row.id}/status/`, "POST", { status: s }, `Holat: ${s}?`)}>{UZ[s]}</button>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <button className={box} disabled={!list.data.previous} onClick={() => setPage(page - 1)}>Oldingi</button>
            <span>{page}-sahifa · jami {list.data.count}</span>
            <button className={box} disabled={!list.data.next} onClick={() => setPage(page + 1)}>Keyingi</button>
          </div>
        </>
      )}
    </section>
  );
}
