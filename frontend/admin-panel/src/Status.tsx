import { useQuery, useQueryClient } from "@tanstack/react-query";
import type { Health } from "../../../shared/types/health";

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

async function getHealth(): Promise<Health> {
  const response = await fetch(`${API}/health/`);
  if (!response.ok && response.status !== 503) throw new Error("API xatosi");
  return response.json();
}

export default function Status() {
  const client = useQueryClient();
  const { data, isFetching, isError } = useQuery({ queryKey: ["health"], queryFn: getHealth });
  const check = () => client.invalidateQueries({ queryKey: ["health"] });
  const text = isFetching ? "Tekshirilmoqda..."
    : isError || !data ? "Backend bilan aloqa yo'q"
    : `Baza: ${data.database} · Redis: ${data.redis}`;

  return (
    <section className="text-center space-y-2">
      <p>{text}</p>
      <button onClick={check} className="underline">Qayta tekshirish</button>
    </section>
  );
}
