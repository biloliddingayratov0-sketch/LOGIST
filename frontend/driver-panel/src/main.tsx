import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

const root = document.documentElement;
root.classList.toggle("dark", localStorage.getItem("theme") === "dark");
const toggle = document.createElement("button");
toggle.className = "theme";
toggle.setAttribute("aria-label", "Yorug‘ yoki tungi rejim");
toggle.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 010 16z" fill="currentColor"/></svg>';
toggle.onclick = () => localStorage.setItem("theme", root.classList.toggle("dark") ? "dark" : "light");
document.body.append(toggle);

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
