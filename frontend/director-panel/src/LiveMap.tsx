import { useQuery, useQueryClient } from "@tanstack/react-query";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";
import { api, getAccess } from "./auth";

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";
const WS = new URL("/ws/live/", new URL(API, window.location.href)).href.replace(/^http/, "ws");
const TILES = import.meta.env.VITE_MAP_TILE_URL ?? "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = import.meta.env.VITE_MAP_ATTRIBUTION ?? "&copy; OpenStreetMap contributors";

// Uzilsa o'sib boruvchi kechikish bilan qayta ulanadi; har ulanishda ma'lumot qayta yuklanadi.
export function useLive() {
  const client = useQueryClient();
  const [online, setOnline] = useState(false);
  useEffect(() => {
    let socket: WebSocket | undefined;
    let timer: number | undefined;
    let delay = 1000;
    let stopped = false;
    const retry = () => {
      if (stopped) return;
      timer = window.setTimeout(connect, delay);
      delay = Math.min(delay * 2, 30000);
    };
    async function connect() {
      try {
        await api("/auth/me/"); // muddati o'tgan bo'lsa token yangilanadi
      } catch {
        return retry();
      }
      if (stopped) return;
      socket = new WebSocket(WS);
      socket.onopen = () => socket!.send(JSON.stringify({ token: getAccess() }));
      socket.onmessage = (e) => {
        if (JSON.parse(e.data).type === "ready") { delay = 1000; setOnline(true); }
        client.invalidateQueries({ queryKey: ["live"] });
        client.invalidateQueries({ queryKey: ["notifications"] });
        client.invalidateQueries({ queryKey: ["track"] });
      };
      socket.onclose = () => { setOnline(false); retry(); };
    }
    connect();
    return () => { stopped = true; window.clearTimeout(timer); socket?.close(); };
  }, []);
  return online;
}

export default function LiveMap({ online }: { online: boolean }) {
  const [selected, setSelected] = useState<number | null>(null);
  const live = useQuery({ queryKey: ["live"], queryFn: () => api("/tracking/live/"), refetchInterval: 30000 });
  const track = useQuery({ queryKey: ["track", selected], queryFn: () => api(`/tracking/?delivery=${selected}&page_size=100`), enabled: selected !== null });
  const places = useQuery({ queryKey: ["places"], queryFn: () => api("/places/?page_size=100") });
  const element = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>(null);
  const layer = useRef<L.LayerGroup>(null);

  useEffect(() => {
    map.current = L.map(element.current!).setView([41.31, 69.28], 11);
    L.tileLayer(TILES, { attribution: ATTRIBUTION, maxZoom: 19 }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => { map.current?.remove(); };
  }, []);

  useEffect(() => {
    layer.current?.clearLayers();
    const dot = (at: [number, number], color: string, text: string) => {
      const label = document.createElement("span");
      label.textContent = text; // HTML sifatida talqin qilinmaydi
      L.circleMarker(at, { radius: 8, color, fillOpacity: 0.8 }).bindTooltip(label).addTo(layer.current!);
    };
    const kinds: Record<string, [string, string]> = { PARKING: ["Parkovka", "#7c3aed"], REST: ["Dam olish", "#0d9488"], FUEL: ["Zapravka", "#ea580c"], RADAR: ["Radar", "#e11d48"] };
    for (const p of places.data?.results ?? []) dot([+p.latitude, +p.longitude], kinds[p.kind][1], `${kinds[p.kind][0]}: ${p.name}`);
    for (const v of live.data ?? []) {
      dot([+v.latitude, +v.longitude], "#2563eb", `${v.vehicle} · № ${v.order}`);
      if (v.delivery !== selected) continue;
      if (v.pickup[0] !== null && v.pickup[1] !== null) dot([+v.pickup[0], +v.pickup[1]], "#16a34a", "Yuklash");
      if (v.destination[0] !== null && v.destination[1] !== null) dot([+v.destination[0], +v.destination[1]], "#dc2626", "Tushirish");
    }
    if (selected !== null && track.data) {
      L.polyline(track.data.results.map((p: any) => [+p.latitude, +p.longitude]), { color: "#60a5fa" }).addTo(layer.current!);
    }
  }, [live.data, track.data, places.data, selected]);

  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-bold">Jonli kuzatuv</h2>
      <p role="status" className={online ? "text-green-500" : "text-amber-500"}>{online ? "Jonli ulanish faol" : "Qayta ulanmoqda..."}</p>
      {live.error && <p role="alert" className="text-red-500">{(live.error as Error).message}</p>}
      <div ref={element} className="h-[60vh] rounded-lg z-0" />
      {live.data?.length === 0 && <p>Hozir joylashuv yuborayotgan faol yetkazish yo‘q.</p>}
      {live.data?.map((v: any) => (
        <button key={v.delivery} className="block w-full text-left rounded-lg border border-slate-500 p-3"
          onClick={() => { setSelected(v.delivery); map.current?.setView([+v.latitude, +v.longitude], 14); }}>
          {v.vehicle} · № {v.order} · oxirgi signal: {new Date(v.recorded_at).toLocaleString()}
          {Date.now() - new Date(v.recorded_at).getTime() > 5 * 60_000 && <span className="text-amber-500"> · GPS signal 5 daqiqadan beri yo‘q</span>}
        </button>
      ))}
    </section>
  );
}
