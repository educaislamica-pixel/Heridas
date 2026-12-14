import { redirect } from "next/navigation";
import { api } from "@/lib/api";
import { num } from "@/lib/labels";

async function save(f: FormData) {
  "use server";
  const wid = String(f.get("wid")); const pid = String(f.get("pid"));
  const t = ["granulation", "epithelial", "slough", "necrosis"].map((k) => num(f.get(`t_${k}`)));
  const tissues = t.some((v) => v !== undefined);
  await api(`/wounds/${wid}/assessments`, { method: "POST", body: JSON.stringify({
    length_cm: num(f.get("length")), width_cm: num(f.get("width")), depth_cm: num(f.get("depth")),
    exudate: f.get("exudate") || undefined, pain_score: num(f.get("pain")), infection_signs: f.get("infection") === "yes",
    ...(tissues ? { tissue_granulation_pct: t[0] ?? 0, tissue_epithelial_pct: t[1] ?? 0, tissue_slough_pct: t[2] ?? 0, tissue_necrosis_pct: t[3] ?? 0 } : {}),
    dressing_used: f.get("dressing") || undefined, notes: f.get("notes") || undefined }) });
  redirect(`/patients/${pid}?tab=heridas`);
}

export default async function Assess({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ pid?: string }> }) {
  const { id } = await params; const { pid = "" } = await searchParams;
  return (
    <form action={save} className="max-w-2xl space-y-6">
      <input type="hidden" name="wid" value={id} /><input type="hidden" name="pid" value={pid} />
      <h1 className="text-2xl font-bold">Nueva valoración de herida</h1>
      <fieldset><legend className="font-semibold">Tamaño (cm)</legend>
        <div className="mt-2 grid grid-cols-3 gap-3">{[["length", "Largo"], ["width", "Ancho"], ["depth", "Profundidad"]].map(([n, l]) => <label key={n} className="text-sm">{l}<input name={n} type="number" step="0.1" min="0" className="field mt-1" /></label>)}</div></fieldset>
      <fieldset><legend className="font-semibold">Exudado</legend>
        <div className="mt-2 flex flex-wrap gap-4 text-sm">{[["none", "Ninguno"], ["scant", "Escaso"], ["moderate", "Moderado"], ["abundant", "Abundante"]].map(([v, l]) => <label key={v} className="flex items-center gap-1"><input type="radio" name="exudate" value={v} />{l}</label>)}</div></fieldset>
      <fieldset><legend className="font-semibold">Tejidos (%, deben sumar 100)</legend>
        <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4">{[["granulation", "Granulación"], ["epithelial", "Epitelización"], ["slough", "Fibrina"], ["necrosis", "Necrosis"]].map(([n, l]) => <label key={n} className="text-sm">{l}<input name={`t_${n}`} type="number" min="0" max="100" className="field mt-1" /></label>)}</div></fieldset>
      <label className="block font-semibold">Dolor (0-10)<input name="pain" type="range" min="0" max="10" defaultValue="0" className="mt-2 w-full" /></label>
      <fieldset><legend className="font-semibold">Signos de infección</legend>
        <div className="mt-2 flex gap-6 text-sm"><label><input type="radio" name="infection" value="yes" /> Sí</label><label><input type="radio" name="infection" value="no" defaultChecked /> No</label></div></fieldset>
      <label className="block text-sm font-semibold">Apósito utilizado<input name="dressing" className="field mt-1" /></label>
      <label className="block text-sm font-semibold">Observaciones<textarea name="notes" rows={4} className="field mt-1" /></label>
      <button className="btn">Guardar valoración</button>
    </form>
  );
}
