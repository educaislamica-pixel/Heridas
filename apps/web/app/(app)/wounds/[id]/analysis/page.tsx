import Link from "next/link";
import { redirect } from "next/navigation";
import { api } from "@/lib/api";
import { woundType, fdate } from "@/lib/labels";
import AutoRefresh from "@/components/AutoRefresh";

const DISCLAIMER = "La decisión clínica final corresponde al profesional sanitario.";
type An = { id: string; status: string; provider: string; model_version: string; prompt_version: string; input_snapshot: unknown; output: Out | null; error?: string;
  professional_rating?: number; professional_decision?: string; professional_notes?: string; created_at: string };
type Out = { objective_description: string; visual_findings: string[]; risks: string[]; expected_evolution: string; care_recommendations: string[];
  requires_professional_review: string[]; image_quality_notes: string; system_alerts: string[] };
const ST: Record<string, string> = { queued: "En cola", running: "Analizando", completed: "Completado", blocked: "Bloqueado", failed: "Error" };
const DEC: Record<string, string> = { accepted: "Aceptado", edited: "Aceptado con cambios", discarded: "Descartado" };

const back = (wid: string, ph: string, extra = "") => `/wounds/${wid}/analysis?photo=${ph}${extra}`;
const detail = (e: unknown) => { const m = String((e as Error).message).match(/"detail":"(.*?)"/); return m ? m[1] : "No se pudo completar la acción."; };

async function request(f: FormData) {
  "use server";
  const wid = String(f.get("wid")), ph = String(f.get("photo"));
  let to = back(wid, ph);
  try { await api(`/photos/${ph}/analyses`, { method: "POST" }); } catch (e) { to = back(wid, ph, `&err=${encodeURIComponent(detail(e))}`); }
  redirect(to);
}
async function feedback(f: FormData) {
  "use server";
  const wid = String(f.get("wid")), ph = String(f.get("photo"));
  await api(`/analyses/${f.get("aid")}/feedback`, { method: "POST", body: JSON.stringify({ rating: Number(f.get("rating")), decision: f.get("decision"), notes: f.get("notes") || undefined }) });
  redirect(back(wid, ph));
}

const List = ({ title, items }: { title: string; items: string[] }) => items.length === 0 ? null : (
  <section><h3 className="font-semibold">{title}</h3><ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{items.map((i, k) => <li key={k}>{i}</li>)}</ul></section>);

export default async function Analysis({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ photo?: string; err?: string }> }) {
  const { id } = await params; const sp = await searchParams;
  const w = await api<{ patient_id: string; location: string; wound_type: string }>(`/wounds/${id}`);
  const photos = await api<{ id: string; taken_at: string }[]>(`/wounds/${id}/photos`);
  const header = <div><h1 className="text-2xl font-bold">Análisis con IA</h1><p className="text-sm text-gray-600">{woundType[w.wound_type]} · {w.location}</p></div>;
  if (photos.length === 0) return <div className="space-y-4">{header}<p className="text-sm">Necesitas al menos una fotografía. <Link className="font-semibold underline" href={`/wounds/${id}/photo`}>Añadir fotografía</Link></p></div>;
  const photo = photos.find((p) => p.id === sp.photo) ?? photos[photos.length - 1];
  const list = await api<An[]>(`/photos/${photo.id}/analyses`);
  const an = list[0];
  const pending = an && (an.status === "queued" || an.status === "running");
  return (
    <div className="space-y-5">
      {header}
      <p className="rounded-lg border border-brand/30 bg-brand-soft p-3 text-sm font-semibold text-brand-dark">{DISCLAIMER}</p>
      {sp.err && <p role="alert" className="rounded-lg border border-alert/40 bg-white p-3 text-sm text-alert">{sp.err}</p>}
      <div className="flex gap-2 overflow-x-auto">{photos.map((p) => (
        <Link key={p.id} href={back(id, p.id)} className={`shrink-0 rounded border p-1 ${p.id === photo.id ? "border-brand" : "border-line"}`}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/api/photos/${p.id}?variant=thumb`} alt={`Fotografía del ${fdate(p.taken_at)}`} className="h-16 w-16 rounded object-cover" /><span className="block text-center text-xs">{fdate(p.taken_at)}</span></Link>))}</div>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,320px)_1fr]">
        <div className="space-y-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/api/photos/${photo.id}?variant=web`} alt="Fotografía seleccionada" className="w-full rounded-lg border border-line" />
          <form action={request}><input type="hidden" name="wid" value={id} /><input type="hidden" name="photo" value={photo.id} />
            <button className="btn w-full" disabled={!!pending}>{an ? "Solicitar un nuevo análisis" : "Analizar con IA"}</button></form>
          <p className="text-xs text-gray-600">Se usa la última valoración de la herida. No se envía el nombre del paciente ni las observaciones libres.</p>
        </div>
        <div className="space-y-4">
          {!an && <p className="text-sm text-gray-600">Esta fotografía aún no tiene análisis.</p>}
          {pending && <AutoRefresh />}
          {an?.status === "failed" && <p role="alert" className="rounded-lg border border-alert/40 bg-white p-3 text-sm text-alert">El análisis falló ({an.error}). Puedes volver a solicitarlo.</p>}
          {an?.status === "blocked" && <p role="alert" className="rounded-lg border border-alert/40 bg-white p-3 text-sm text-alert">El resultado se bloqueó por el filtro de seguridad y no se muestra. Puedes volver a solicitarlo.</p>}
          {an?.output && (
            <article className="space-y-4 rounded-lg border border-line bg-white p-5">
              {an.provider === "mock" && <p className="rounded bg-yellow-100 p-2 text-sm">Proveedor de prueba: el contenido no procede de un modelo real.</p>}
              {an.output.system_alerts.length > 0 && <section className="rounded border border-alert/40 p-3"><h3 className="font-semibold text-alert">Alertas del sistema (reglas fijas, no de la IA)</h3><ul className="mt-1 list-disc pl-5 text-sm">{an.output.system_alerts.map((a, k) => <li key={k}>{a}</li>)}</ul></section>}
              <section><h3 className="font-semibold">Descripción objetiva</h3><p className="mt-1 text-sm">{an.output.objective_description}</p></section>
              <List title="Posibles hallazgos visuales" items={an.output.visual_findings} />
              <List title="Riesgos detectados" items={an.output.risks} />
              {an.output.expected_evolution && <section><h3 className="font-semibold">Evolución esperada</h3><p className="mt-1 text-sm">{an.output.expected_evolution}</p></section>}
              <List title="Recomendaciones de cuidados (a valorar por el profesional)" items={an.output.care_recommendations} />
              <List title="Requiere valoración profesional" items={an.output.requires_professional_review} />
              {an.output.image_quality_notes && <section><h3 className="font-semibold">Calidad de la imagen</h3><p className="mt-1 text-sm">{an.output.image_quality_notes}</p></section>}
              <p className="border-t border-line pt-3 text-sm font-semibold">{DISCLAIMER}</p>
              <p className="text-xs text-gray-500">{an.provider} · {an.model_version} · prompt {an.prompt_version} · {fdate(an.created_at)}</p>
              <details className="text-xs"><summary className="cursor-pointer font-semibold">Datos enviados a la IA</summary><pre className="mt-2 overflow-x-auto rounded bg-mist p-2">{JSON.stringify(an.input_snapshot, null, 2)}</pre></details>
            </article>)}
          {an?.output && (an.professional_decision ? (
            <p className="rounded-lg border border-line bg-white p-4 text-sm">Tu valoración: <b>{DEC[an.professional_decision]}</b>, utilidad {an.professional_rating}/5{an.professional_notes ? ` · ${an.professional_notes}` : ""}.</p>
          ) : (
            <form action={feedback} className="space-y-3 rounded-lg border border-line bg-white p-4">
              <input type="hidden" name="wid" value={id} /><input type="hidden" name="photo" value={photo.id} /><input type="hidden" name="aid" value={an.id} />
              <h3 className="font-semibold">Tu valoración de este análisis</h3>
              <div className="flex flex-wrap gap-4 text-sm">{Object.entries(DEC).map(([k, v]) => <label key={k}><input type="radio" name="decision" value={k} required /> {v}</label>)}</div>
              <label className="block text-sm">Utilidad (1-5)<select name="rating" className="field mt-1 max-w-[6rem]">{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select></label>
              <label className="block text-sm">Notas (qué corriges o por qué lo descartas)<textarea name="notes" rows={2} className="field mt-1" /></label>
              <button className="btn">Guardar valoración</button>
            </form>))}
          {list.length > 1 && <p className="text-xs text-gray-500">Análisis anteriores de esta foto: {list.slice(1).map((a) => `${fdate(a.created_at)} (${ST[a.status]})`).join(", ")}.</p>}
        </div>
      </div>
    </div>
  );
}
