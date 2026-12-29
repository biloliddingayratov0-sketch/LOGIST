import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, login, logout, resetPassword, restore, sendCode, setOnExpired, type User } from "./auth";
import { Spotify, YouTube } from "./Media";
import Nav from "./Nav";
import Social from "./Social";
import { Art, Icon, Loader, setTheme, THEMES } from "./ui";

const STATUS: Record<string, string> = { ASSIGNED: "Biriktirilgan", PICKED_UP: "Olib ketildi", IN_TRANSIT: "Yo‘lda", DELIVERED: "Yetkazildi", CANCELLED: "Bekor qilingan" };
const NEXT: Record<string, [string, string]> = { ASSIGNED: ["PICKED_UP", "Yukni oldim"], PICKED_UP: ["IN_TRANSIT", "Yo‘lga chiqdim"], IN_TRANSIT: ["DELIVERED", "Yetkazdim"] };
const TABS = [["home", "Asosiy"], ["orders", "Buyurtma"], ["notes", "Xabar"], ["music", "Musiqa"], ["video", "Video"], ["profile", "Profil"]];
const card = "card space-y-2";
const button = "primary block w-full rounded-xl p-3 text-center font-semibold disabled:opacity-50";

// Har 15 soniyada yangilanadi.
function useData(path: string) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const reload = useCallback(() => api(path).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message)), [path]);
  useEffect(() => {
    reload();
    const timer = setInterval(reload, 15000);
    return () => clearInterval(timer);
  }, [reload]);
  return { data, error, reload };
}

function Delivery({ d, reload }: { d: any; reload: () => void }) {
  const [share, setShare] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [nav, setNav] = useState(false);
  const order = d.order_detail;
  const active = d.status === "PICKED_UP" || d.status === "IN_TRANSIT";
  const next = NEXT[d.status];

  useEffect(() => {
    if (!share || !active) return;
    let last = 0;
    const watch = navigator.geolocation.watchPosition(
      ({ coords, timestamp }) => {
        if (Date.now() - last < 15000) return;
        last = Date.now();
        api("/tracking/", { delivery: d.id, latitude: coords.latitude.toFixed(6), longitude: coords.longitude.toFixed(6), recorded_at: new Date(timestamp).toISOString() })
          .then(() => setMessage(`Joylashuv yuborildi: ${new Date().toLocaleTimeString()}`))
          .catch((e) => setMessage(e.message));
      },
      (e) => { setMessage(`Joylashuv olinmadi: ${e.message}`); setShare(false); },
      { enableHighAccuracy: true },
    );
    return () => navigator.geolocation.clearWatch(watch);
  }, [share, active, d.id]);

  async function move() {
    if (!window.confirm(`${next[1]}?`)) return;
    setBusy(true);
    try {
      await api(`/deliveries/${d.id}/status/`, { status: next[0] });
      reload();
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }

  async function accept() {
    setBusy(true);
    try {
      await api(`/deliveries/${d.id}/accept/`, {});
      reload();
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }

  async function reject() {
    const reason = window.prompt("Rad etish sababi:");
    if (reason === null) return;
    setBusy(true);
    try {
      await api(`/deliveries/${d.id}/reject/`, { reason });
      reload();
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }

  return (
    <article className={card}>
      <div className="flex justify-between text-sm"><h2 className="font-bold">№ {order.number}</h2><span className="font-semibold" style={{ color: "var(--accent)" }}>{STATUS[d.status]}</span></div>
      {d.status !== "CANCELLED" && <ol className="steps">
        {["Biriktirildi", "Olindi", "Yo‘lda", "Yetkazildi"].map((title, i) => <li key={title} className={i <= ["ASSIGNED", "PICKED_UP", "IN_TRANSIT", "DELIVERED"].indexOf(d.status) ? "done" : ""}>{title}</li>)}
      </ol>}
      <div className="path">
        <div><small>Yuklash joyi</small><p>{order.pickup_address}</p></div>
        <div><small>Tushirish joyi</small><p>{order.destination_address}</p></div>
      </div>
      <p>Mijoz: <b>{order.customer_name}</b></p>
      <p className="text-slate-500">{order.weight_kg} kg · {d.vehicle_label}</p>
      {next && (
        <>
          <a className="field block text-center font-semibold" target="_blank" rel="noreferrer"
            href={`https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(d.status === "ASSIGNED" ? order.pickup_address : order.destination_address)}`}>
            Xaritada ko‘rish
          </a>
          <button className={button} onClick={() => setNav(!nav)}>{nav ? "Navigatsiyani yopish" : "Truck navigatsiya"}</button>
          {nav && <Nav key={d.status} delivery={d.id} />}
          {active && <label className="flex justify-between">Joylashuvni ulashish <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} /></label>}
          {d.status === "ASSIGNED" && !d.accepted_at
            ? <button className="block w-full rounded-xl bg-green-600 text-white p-3 font-semibold disabled:opacity-50" disabled={busy} onClick={accept}>Qabul qilish</button>
            : <button className={button} disabled={busy} onClick={move}>{next[1]}</button>}
          {d.status === "ASSIGNED" && !d.accepted_at && <button className="block w-full rounded-xl bg-red-600 text-white p-3 font-semibold disabled:opacity-50" disabled={busy} onClick={reject}>Rad etish</button>}
        </>
      )}
      {message && <p role="status" className="text-amber-700">{message}</p>}
    </article>
  );
}

function Home({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [tab, setTab] = useState("home");
  const [part, setPart] = useState(0);
  const deliveries = useData("/deliveries/?page_size=100");
  const notes = useData("/notifications/");
  const rows = deliveries.data?.results.filter((d: any) => (d.status === "DELIVERED" ? 1 : d.status === "CANCELLED" ? 2 : 0) === part);
  const active = deliveries.data?.results.find((d: any) => !["DELIVERED", "CANCELLED"].includes(d.status));

  return (
    <div className="space-y-3 pb-20">
      {(deliveries.error || notes.error) && <p role="alert" className="text-amber-700">{deliveries.error || notes.error}</p>}
      {tab === "home" && (
        <>
          <div className="header">
            <div className="flex items-center gap-3">
              <div className="avatar">{(user.full_name || user.email)[0].toUpperCase()}</div>
              <div className="min-w-0">
                <p className="text-sm opacity-80">{new Date().getHours() < 12 ? "Xayrli tong" : new Date().getHours() < 18 ? "Xayrli kun" : "Xayrli kech"}</p>
                <p className="truncate text-xl font-bold">{user.full_name || user.email}</p>
              </div>
              <button className="bell" aria-label="Xabarlar" onClick={() => setTab("notes")}><Icon name="notes" />{notes.data?.results.some((n: any) => !n.is_read) && <i />}</button>
            </div>
          </div>
          {deliveries.data && <div className="stats">
            {([["Yangi", ["ASSIGNED"]], ["Yo‘lda", ["PICKED_UP", "IN_TRANSIT"]], ["Yetkazildi", ["DELIVERED"]]] as const).map(([title, statuses]) => (
              <div key={title}>
                <p className="text-2xl font-extrabold">{deliveries.data.results.filter((d: any) => (statuses as readonly string[]).includes(d.status)).length}</p>
                <p className="text-xs text-slate-500">{title}</p>
              </div>
            ))}
          </div>}
          {active ? <Delivery d={active} reload={deliveries.reload} /> : deliveries.data && <div className="card empty"><Icon name="orders" size={56} /><b>Hozircha yuk yo‘q</b><p className="text-sm text-slate-500">Yangi buyurtma biriktirilsa, shu yerda ko‘rinadi.</p></div>}
        </>
      )}
      {tab === "orders" && (
        <>
          <div className="grid grid-cols-3 gap-1 rounded-2xl bg-white p-1">
            {["Faol", "Yetkazilgan", "Bekor"].map((title, i) => <button key={title} aria-pressed={part === i} onClick={() => setPart(i)} className={`rounded-xl text-sm font-semibold ${part === i ? "primary" : ""}`}>{title}</button>)}
          </div>
          {!deliveries.data && <p>Yuklanmoqda...</p>}
          {rows?.length === 0 && <p className="text-slate-500">Hozircha buyurtma yo‘q.</p>}
          {rows?.map((d: any) => <Delivery key={d.id} d={d} reload={deliveries.reload} />)}
        </>
      )}
      {tab === "notes" && (
        <>
          <button className={button} onClick={() => api("/notifications/read-all/", {}).then(notes.reload)}>Barchasini o‘qilgan qilish</button>
          {notes.data?.results.map((n: any) => <p key={n.id} className={`${card} ${n.is_read ? "opacity-60" : ""}`}>{n.message}</p>)}
          {notes.data?.results.length === 0 && <p>Xabar yo‘q.</p>}
        </>
      )}
      <div hidden={tab !== "music"}><Spotify /></div>
      {tab === "video" && <YouTube />}
      {tab === "profile" && (
        <div className={card}>
          <h2 className="text-lg font-bold">{user.full_name || "Haydovchi"}</h2>
          <p>{user.email}</p>
          <p className="font-semibold">Rang</p>
          <div className="grid grid-cols-5 justify-items-center gap-3">
            {Object.entries(THEMES).map(([name, [, color]]) => <button key={name} aria-label={name} title={name} onClick={() => setTheme(name)} className="h-12 w-12 rounded-full" style={{ background: color }} />)}
          </div>
          <button className={button} onClick={onLogout}>Chiqish</button>
        </div>
      )}
      <nav className="dock">
        {TABS.map(([key, title]) => (
          <button key={key} onClick={() => setTab(key)} aria-label={title} title={title} aria-current={tab === key ? "page" : undefined}><Icon name={key} />{tab === key && <span>{title}</span>}</button>
        ))}
      </nav>
    </div>
  );
}

const input = "field";

function SignIn({ onDone, startError }: { onDone: (u: User) => void; startError: string }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [waiting, setWaiting] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setMessage("");
    const pause = new Promise((done) => setTimeout(done, 1500)); // animatsiya ko‘rinib ulgursin
    try {
      if (waiting) {
        const user = await login(email, String(form.get("code")));
        await pause;
        onDone(user);
      } else {
        const address = String(form.get("email")).trim();
        const sent = await sendCode(mode, address, String(form.get("password")));
        await pause;
        setEmail(address);
        setWaiting(true);
        setMessage(sent ? "Kod emailingizga yuborildi (Spam papkasini ham tekshiring)." : "Kod backend terminalida chiqdi.");
      }
    } catch (x) {
      setMessage((x as Error).message);
    }
    setBusy(false);
  }

  return (
    <form key={waiting ? "code" : mode} onSubmit={submit} className="space-y-3">
      {busy && <div className="loader over"><Loader text="Kirilmoqda..." /></div>}
      {waiting ? (
        <input name="code" required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} placeholder="6 xonali kod" className={`${input} text-center text-2xl tracking-widest`} />
      ) : (
        <>
          <input name="email" type="email" required placeholder="Email" className={input} />
          <input name="password" type="password" required minLength={8} placeholder="Parol (kamida 8 belgi)" className={input} />
        </>
      )}
      {!waiting && mode === "login" && <button type="button" className="block ml-auto text-sm underline" onClick={async (e) => {
        const address = String(new FormData(e.currentTarget.form!).get("email")).trim();
        if (!address) return setMessage("Avval emailingizni yozing.");
        try { await resetPassword(address); setMessage("Hisob mavjud bo‘lsa, tiklash havolasi emailga yuborildi."); }
        catch (x) { setMessage((x as Error).message); }
      }}>Parolni unutdim</button>}
      <button disabled={busy} className={button}>{waiting ? "Tasdiqlash" : mode === "login" ? "Kirish" : "Ro‘yxatdan o‘tish"}</button>
      {(message || startError) && <p role="alert" className="text-amber-700 text-center">{message || startError}</p>}
      <button type="button" className="block w-full underline" onClick={() => { setMessage(""); if (waiting) setWaiting(false); else setMode(mode === "login" ? "register" : "login"); }}>
        {waiting ? "Orqaga" : mode === "login" ? "Ro‘yxatdan o‘tish" : "Hisobim bor"}
      </button>
    </form>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [error, setError] = useState("");
  const [splash, setSplash] = useState(true);
  useEffect(() => { const t = setTimeout(() => setSplash(false), 2200); return () => clearTimeout(t); }, []);
  useEffect(() => {
    setOnExpired(() => setUser(null));
    restore().then(setUser).catch(() => { setUser(null); setError("Backend bilan aloqa yo‘q."); });
  }, []);

  if (splash || user === undefined) return <Loader full text="Yuklanmoqda..." />;

  if (!user) return (
    <div className="mx-auto max-w-md min-h-screen">
      <Art />
      <main className="sheet space-y-4">
        <div className="text-center">
          <h1 className="text-2xl font-extrabold">Xush kelibsiz</h1>
          <p className="text-slate-500">LOGIX haydovchi paneli</p>
        </div>
        <SignIn onDone={setUser} startError={error} />
        <Social onDone={setUser} />
      </main>
    </div>
  );

  return (
    <main className="mx-auto max-w-md min-h-screen p-4">
      <Home user={user} onLogout={() => logout().finally(() => setUser(null))} />
    </main>
  );
}
