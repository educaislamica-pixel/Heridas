import Link from "next/link";
import { redirect } from "next/navigation";
import { api } from "@/lib/api";
import { sex, age, fdate, woundType, status } from "@/lib/labels";
type P = { id: string; full_name: string; birth_date: string; sex: string; main_diagnosis?: string; comorbidities: string[]; allergies: string[]; relevant_history?: string; photo_consent_at?: string; admission_date: string };
type W = { id: string; location: string; wound_type: string; status: string; classification?: string };

async function consent(f: FormData) {
  "use server";
  const id = String(f.get("pid"));
  await api(`/patients/${id}`, { method: "PATCH", body: JSON.stringify({ photo_consent_at: new Date().toISOString() }) });
  redirect(`/patients/${id}`);
}

async function genReport(f: FormData) {
  "use server";
  const id = String(f.get("pid"));
  let to = `/patients/${id}?tab=informes`;
  try {
    await api("/reports", { method: "POST", body: JSON.stringify({ wound_id: f.get("wound_id"), period_start: f.get("from") || undefined, period_end: f.get("to") || undefined, include_ai: f.get("include_ai") === "on" }) });
  } catch (e) { to += `&err=${encodeURIComponent("No se pudo generar el informe. Revisa las fechas e inténtalo de nuevo.")}`; }
  redirect(to);
}

async function addWound(f: FormData) {
  "use server";
  const id = String(f.get("pid"));
  await api(`/patients/${id}/wounds`, { method: "POST", body: JSON.stringify({ location: f.get("location"), wound_type: f.get("wound_type"), classification: f.get("classification") || undefined }) });
  redirect(`/patients/${id}?tab=heridas`);
}

export default async function PatientPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ tab?: string; err?: string }> }) {
  const { id } = await params; const { tab = "resumen", err } = await searchParams;
  const [p, wounds, reps] = await Promise.all([api<P>(`/patients/${id}`), api<W[]>(`/patients/${id}/wounds`), api<{ id: string; wound_id: string; version: number; created_at: string }[]>(`/patients/${id}/reports`)]);
  const tabs = [["resumen", "Resumen"], ["heridas", "Heridas"], ["evolucion", "Evolución"], ["informes", "Informes"]];
  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl font-bold">{p.full_name}</h1>
        <p className="text-sm text-gray-600">{age(p.birth_date)} años · {sex[p.sex]} · Alta {fdate(p.admission_date)}</p>
        {p.allergies.length > 0 && <p className="mt-2"><span className="chip bg-red-100 text-alert">Alergias: {p.allergies.join(", ")}</span></p>}
      </header>
      <nav className="flex gap-1 border-b border-line">{tabs.map(([k, t]) => <Link key={k} href={`?tab=${k}`} className={`px-4 py-2 text-sm font-semibold ${tab === k ? "border-b-2 border-brand text-brand-dark" : "text-gray-600"}`}>{t}</Link>)}</nav>
      {tab === "resumen" && (
        <dl className="grid gap-4 rounded-lg border border-line bg-white p-5 text-sm sm:grid-cols-2">
          <div><dt className="font-semibold">Diagnóstico principal</dt><dd>{p.main_diagnosis ?? "—"}</dd></div>
          <div><dt className="font-semibold">Comorbilidades</dt><dd>{p.comorbidities.join(", ") || "—"}</dd></div>
          <div className="sm:col-span-2"><dt className="font-semibold">Antecedentes relevantes</dt><dd>{p.relevant_history ?? "—"}</dd></div>
          <div><dt className="font-semibold">Heridas registradas</dt><dd>{wounds.length}</dd></div>
          <div><dt className="font-semibold">Consentimiento para fotografías</dt><dd>{p.photo_consent_at ? `Registrado el ${fdate(p.photo_consent_at)}` : <form action={consent}><input type="hidden" name="pid" value={p.id} /><button className="btn-ghost mt-1">Registrar consentimiento</button></form>}</dd></div>
        </dl>)}
      {tab === "heridas" && (
        <div className="space-y-4">
          {wounds.map((w) => (
            <div key={w.id} className="flex items-center justify-between rounded-lg border border-line bg-white p-4">
              <div><p className="font-semibold">{woundType[w.wound_type]} · {w.location}</p><p className="text-sm text-gray-600">{status[w.status]}{w.classification ? ` · ${w.classification}` : ""}</p></div>
              <div className="flex flex-wrap gap-2"><Link href={`/wounds/${w.id}/assess?pid=${p.id}`} className="btn">Nueva valoración</Link><Link href={`/wounds/${w.id}/photo`} className="btn-ghost">Añadir foto</Link><Link href={`/wounds/${w.id}/evolution`} className="btn-ghost">Evolución</Link><Link href={`/wounds/${w.id}/analysis`} className="btn-ghost">Análisis IA</Link></div>
            </div>))}
          <form action={addWound} className="grid gap-3 rounded-lg border border-line bg-white p-4 sm:grid-cols-4">
            <input type="hidden" name="pid" value={p.id} />
            <select name="location" className="field"><option>Sacro</option><option>Talón</option><option>Trocánter</option><option>Pierna</option><option>Pie</option><option>Otros</option></select>
            <select name="wound_type" className="field">{Object.entries(woundType).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
            <input name="classification" placeholder="Clasificación (opcional)" className="field" />
            <button className="btn">Añadir herida</button>
          </form>
        </div>)}
      {tab === "evolucion" && (wounds.length === 0 ? <p className="text-sm text-gray-600">Añade una herida para ver su evolución.</p> : <ul className="space-y-2">{wounds.map((w) => <li key={w.id}><Link className="font-semibold text-brand-dark underline" href={`/wounds/${w.id}/evolution`}>{woundType[w.wound_type]} · {w.location}</Link></li>)}</ul>)}
      {tab === "informes" && (
        <div className="max-w-2xl space-y-4">
          {err && <p role="alert" className="rounded-lg border border-alert/40 bg-white p-3 text-sm text-alert">{err}</p>}
          {wounds.length === 0 ? <p className="text-sm text-gray-600">Registra una herida para generar informes.</p> : (
            <form action={genReport} className="space-y-3 rounded-lg border border-line bg-white p-4">
              <input type="hidden" name="pid" value={p.id} />
              <h2 className="font-bold">Nuevo informe PDF</h2>
              <label className="block text-sm font-semibold">Herida<select name="wound_id" className="field mt-1">{wounds.map((w) => <option key={w.id} value={w.id}>{woundType[w.wound_type]} · {w.location}</option>)}</select></label>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block text-sm font-semibold">Desde (opcional)<input type="date" name="from" className="field mt-1" /></label>
                <label className="block text-sm font-semibold">Hasta (opcional)<input type="date" name="to" className="field mt-1" /></label>
              </div>
              <label className="flex items-start gap-2 text-sm"><input type="checkbox" name="include_ai" defaultChecked className="mt-1" /> Incluir recomendaciones de la IA que hayas aceptado (los análisis sin validar o descartados nunca se incluyen)</label>
              <button className="btn">Generar PDF</button>
            </form>)}
          <ul className="space-y-2">{reps.map((r) => { const w = wounds.find((x) => x.id === r.wound_id); return (
            <li key={r.id} className="flex items-center justify-between rounded-lg border border-line bg-white p-3 text-sm">
              <span>Informe v{r.version} · {w ? `${woundType[w.wound_type]} · ${w.location}` : "Herida"} · {fdate(r.created_at)}</span>
              <a className="btn-ghost" href={`/api/reports/${r.id}`} target="_blank">Abrir PDF</a></li>); })}</ul>
          {reps.length === 0 && <p className="text-sm text-gray-600">Aún no has generado informes.</p>}
        </div>)}
    </div>
  );
}
