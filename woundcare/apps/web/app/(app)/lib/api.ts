import { getServerSession } from "next-auth";
import { authOptions, API } from "./auth";

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const s: any = await getServerSession(authOptions);
  const shared = process.env.API_SHARED_SECRET;
  if (!shared) throw new Error("Falta API_SHARED_SECRET en el entorno web");
  const res = await fetch(`${API}/api/v1${path}`, {
    ...init, cache: "no-store",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${s?.accessToken}`, "X-Internal-API-Key": shared, ...init.headers },
  });
  if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  return (res.status === 204 ? undefined : await res.json()) as T;
}
