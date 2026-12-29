import { useEffect, useRef, useState } from "react";
import { socialLogin, type User } from "./auth";

const GOOGLE = import.meta.env.VITE_GOOGLE_CLIENT_ID;
const FACEBOOK = import.meta.env.VITE_FACEBOOK_APP_ID;
const w = window as any;

function load(src: string, ready: () => void) {
  const script = document.createElement("script");
  script.src = src;
  script.async = true;
  script.onload = ready;
  document.head.appendChild(script);
}

export default function Social({ onDone }: { onDone: (u: User) => void }) {
  const google = useRef<HTMLDivElement>(null);
  const [message, setMessage] = useState("");

  const finish = (provider: "google" | "facebook", token: string) =>
    socialLogin(provider, token).then(onDone).catch((e) => setMessage(e.message));

  useEffect(() => {
    if (GOOGLE) load("https://accounts.google.com/gsi/client", () => {
      w.google.accounts.id.initialize({ client_id: GOOGLE, callback: (r: any) => finish("google", r.credential) });
      if (google.current) w.google.accounts.id.renderButton(google.current, { width: 320, text: "continue_with" });
    });
    if (FACEBOOK) load("https://connect.facebook.net/en_US/sdk.js", () => w.FB.init({ appId: FACEBOOK, version: "v21.0" }));
  }, []);

  function facebook() {
    if (!FACEBOOK || !w.FB) return setMessage("Facebook sozlanmagan yoki hali yuklanmadi.");
    w.FB.login((r: any) => { if (r.authResponse) finish("facebook", r.authResponse.accessToken); }, { scope: "email" });
  }

  return (
    <div className="space-y-3">
      <p className="text-center text-sm text-slate-500">yoki</p>
      {GOOGLE ? <div ref={google} className="flex justify-center" />
        : <button type="button" className="field font-semibold" onClick={() => setMessage("Google sozlanmagan: VITE_GOOGLE_CLIENT_ID kiriting.")}>Google orqali kirish</button>}
      <button type="button" className="block w-full rounded-xl p-3 font-semibold text-white" style={{ background: "#1877f2" }} onClick={facebook}>Facebook orqali kirish</button>
      {message && <p role="alert" className="text-center text-amber-700">{message}</p>}
    </div>
  );
}
