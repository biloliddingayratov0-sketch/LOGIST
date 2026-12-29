import { useEffect, useState, type FormEvent } from "react";
import { api } from "./auth";

type Video = { id: string; title: string };
const field = "field";

// Faqat GPS to‘xtaganini 10 soniya tasdiqlasa true. Noma’lum holatda video yopiq.
function useStopped() {
  const [stopped, setStopped] = useState(false);
  useEffect(() => {
    let anchor: GeolocationCoordinates | null = null;
    let since = 0;
    let lastFix = 0;
    const reset = () => { anchor = null; setStopped(false); };
    const check = () => navigator.geolocation?.getCurrentPosition(({ coords }) => {
      if (coords.accuracy > 50) return reset();
      lastFix = Date.now();
      const moved = anchor
        ? Math.hypot(coords.latitude - anchor.latitude, (coords.longitude - anchor.longitude) * Math.cos((coords.latitude * Math.PI) / 180)) * 111_320
        : Infinity;
      if (moved > 30 || (coords.speed ?? 0) > 1.5) {
        anchor = coords;
        since = Date.now();
        setStopped(false);
      } else setStopped(Date.now() - since >= 10_000);
    }, reset, { enableHighAccuracy: true, maximumAge: 0, timeout: 5000 });
    check();
    const timer = setInterval(() => {
      if (Date.now() - lastFix > 10_000) reset();
      check();
    }, 3000);
    return () => clearInterval(timer);
  }, []);
  return stopped;
}

export function YouTube() {
  const stopped = useStopped();
  const [videos, setVideos] = useState<Video[]>([]);
  const [playing, setPlaying] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => { if (!stopped) setPlaying(""); }, [stopped]);

  async function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = String(new FormData(e.currentTarget).get("q"));
    try {
      setVideos((await api(`/youtube/search/?q=${encodeURIComponent(q)}`)).results);
      setMessage("");
    } catch (x) {
      setMessage((x as Error).message);
    }
  }

  if (!stopped) return <p className="card">Video yopiq. U faqat mashina to‘xtagani GPS orqali tasdiqlanganda ochiladi.</p>;

  return (
    <div className="space-y-3">
      <form onSubmit={search}><input name="q" required maxLength={100} placeholder="YouTube’dan qidirish" className={field} /></form>
      {message && <p role="alert" className="text-amber-700">{message}</p>}
      {playing && <iframe className="aspect-video w-full rounded-xl" src={`https://www.youtube.com/embed/${playing}?playsinline=1`} title="YouTube" allow="encrypted-media; picture-in-picture" referrerPolicy="strict-origin-when-cross-origin" allowFullScreen />}
      {videos.map((v) => <button key={v.id} onClick={() => setPlaying(v.id)} className="block w-full card text-left">{v.title}</button>)}
    </div>
  );
}

export function Spotify() {
  const [path, setPath] = useState(() => localStorage.getItem("spotify") ?? "");

  function save(value: string) {
    const found = value.match(/open\.spotify\.com\/(?:intl-\w+\/)?(playlist|album|track|show|episode)\/([A-Za-z0-9]+)/);
    if (!found) return;
    const next = `${found[1]}/${found[2]}`;
    localStorage.setItem("spotify", next);
    setPath(next);
  }

  return (
    <div className="space-y-3">
      <input onChange={(e) => save(e.target.value)} placeholder="Spotify pleylist havolasini qo‘ying" className={field} />
      {path && <iframe className="w-full rounded-xl" height={352} src={`https://open.spotify.com/embed/${path}`} title="Spotify" allow="autoplay; encrypted-media" />}
    </div>
  );
}
