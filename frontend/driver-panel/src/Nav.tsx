import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";
import { api } from "./auth";

const KINDS: Record<string, [string, string]> = { PARKING: ["Parkovka", "#7c3aed"], REST: ["Dam olish", "#0d9488"], FUEL: ["Zapravka", "#ea580c"], RADAR: ["Radar", "#e11d48"] };

export default function Nav({ delivery }: { delivery: number }) {
  const element = useRef<HTMLDivElement>(null);
  const [route, setRoute] = useState<any>(null);
  const [message, setMessage] = useState("Joylashuv aniqlanmoqda...");

  useEffect(() => {
    const map = L.map(element.current!).setView([41.31, 69.28], 11);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors", maxZoom: 19 }).addTo(map);
    let gone = false;
    const dot = (at: [number, number], color: string, text: string) => {
      const label = document.createElement("span");
      label.textContent = text;
      const link = document.createElement("a");
      link.textContent = `${text} — yo‘l ko‘rsatish`;
      link.href = `https://www.google.com/maps/dir/?api=1&destination=${at[0]},${at[1]}`;
      link.target = "_blank";
      link.rel = "noreferrer";
      L.circleMarker(at, { radius: 8, color, fillOpacity: 0.8 }).bindTooltip(label).bindPopup(link).addTo(map);
    };
    api("/places/?page_size=100").then((d) => {
      if (!gone) for (const p of d.results) dot([+p.latitude, +p.longitude], KINDS[p.kind][1], `${KINDS[p.kind][0]}: ${p.name}`);
    }).catch(() => {});
    navigator.geolocation.getCurrentPosition(async ({ coords }) => {
      if (gone) return;
      L.circleMarker([coords.latitude, coords.longitude], { radius: 9, color: "#2563eb", fillOpacity: 1 }).addTo(map);
      map.setView([coords.latitude, coords.longitude], 13);
      try {
        const data = await api(`/deliveries/${delivery}/route/?lat=${coords.latitude}&lng=${coords.longitude}`);
        if (gone) return;
        setRoute(data);
        setMessage("");
        map.fitBounds(L.polyline(data.points, { color: "#3b82f6", weight: 5 }).addTo(map).getBounds());
      } catch (e) {
        if (!gone) setMessage((e as Error).message);
      }
    }, (e) => setMessage(`Joylashuv olinmadi: ${e.message}`), { enableHighAccuracy: true, timeout: 15000 });
    return () => { gone = true; map.remove(); };
  }, [delivery]);

  return (
    <div className="space-y-2">
      <div ref={element} className="h-80 rounded-xl z-0 relative" />
      {message && <p role="status" className="text-amber-700">{message}</p>}
      {route && (
        <>
          <p className="font-bold">{route.distance_km} km · taxminan {route.duration_min} daqiqa</p>
          {route.warnings.map((w: string, i: number) => <p key={i} className="text-amber-700">{w}</p>)}
          <p className="text-sm text-slate-500">Yo‘l belgilariga amal qiling: xarita cheklovlari to‘liq bo‘lmasligi mumkin.</p>
          <ol className="list-decimal pl-5 text-sm">{route.steps.map((s: string, i: number) => <li key={i}>{s}</li>)}</ol>
        </>
      )}
    </div>
  );
}
