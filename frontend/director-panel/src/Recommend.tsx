import { useState } from "react";
import { api } from "./auth";
import { queryClient } from "./query";

type Row = { driver: number; vehicle: number; name: string; plate: string; capacity_kg: number; distance_km: number | null; location_at: string | null };

export default function Recommend({ order }: { order: number }) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }

  const load = () => run(async () => setRows(await api(`/orders/${order}/recommendations/`)));
  const assign = (r: Row) => run(async () => {
    if (!window.confirm(`${r.name} (${r.plate}) biriktirilsinmi?`)) return;
    await api("/deliveries/", { order, driver: r.driver, vehicle: r.vehicle });
    setRows(null);
    await queryClient.invalidateQueries();
  });

  return (
    <div className="space-y-1 text-left">
      <button type="button" className="underline" disabled={busy} onClick={rows ? () => setRows(null) : load}>{rows ? "Yopish" : "Haydovchi tavsiyasi"}</button>
      {rows?.length === 0 && <p>Mos bo‘sh haydovchi yo‘q.</p>}
      {rows?.map((r) => (
        <p key={r.driver}>
          {r.name} · {r.plate} · {r.capacity_kg} kg · {r.distance_km === null ? "masofa noma’lum" : `${r.distance_km} km (to‘g‘ri chiziq, ${new Date(r.location_at!).toLocaleString()})`}{" "}
          <button type="button" className="underline text-blue-400" disabled={busy} onClick={() => assign(r)}>Biriktirish</button>
        </p>
      ))}
      {message && <p role="alert" className="text-amber-500">{message}</p>}
    </div>
  );
}
