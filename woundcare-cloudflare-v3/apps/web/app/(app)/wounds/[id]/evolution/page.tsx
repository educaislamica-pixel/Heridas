import Link from "next/link";
import { api } from "@/lib/api";
import { woundType, fdate } from "@/lib/labels";
import LineChart from "@/components/LineChart";

type Ph = { id: string; taken_at: string; has_scale_marker: boolean };
type As = { assessed_at: string; area_cm2?: number; exudate?: string; pain_score?: number; tissue_granulation_pct?: number; tissue_epithelial_pct?: number; tissue_slough_pct?: number; tissue_necrosis_pct?: number };
const EXU: Record<string, number> = { none: 0, scant: 1, moderate: 2, abundant: 3 };
const DAY = 86400000;

export default async function Evolution({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const w = await api<{ patient_id: string; location: string; wound_type: string }>(`/wounds/${id}`);
  const [p, photos, as] = await Promise.all([api<{ full_name: string }>(`/patients/${w.patient_id}`), api<Ph[]>(`/wounds/${id}/photos`), api<As[]>(`/wounds/${id}/assessments`)]);
  const t = (a: As) => new Date(a.assessed_at).getTime();
  const pts = (f: (a: As) => number | null | undefined) => as.flatMap((a) => { const v = f(a); return v == null ? [] : [{ t: t(a), y: Number(v) }]; });
  const areas = pts((a) => a.area_cm2);
  const first = photos[0] && new Date(photos[0].taken_at).getTime();
  const compare = first === undefined ? [] : [0, 7, 15, 30].map((d) => {
    const ph = photos.reduce((b, c) => Math.abs((new Date(c.taken_at).getTime() - first) / DAY - d) < Math.abs((new Date(b.taken_at).getTime() - first) / DAY - d) ? c : b);
    return { target: d, ph, real: Math.round((new Date(ph.taken_at).getTime() - first) / DAY) };
  }).filter((c, i, a) => a.findIndex((x) => x.ph.id === c.ph.id) === i);
  const delta = areas.length >= 2 ? Math.round(((areas[areas.length - 1].y - areas[0].y) / areas[0].y) * 100) : null;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h1 className="text-2xl font-bold">Evolución</h1><p className="text-sm text-gray-600"><Link className="underline" href={`/patients/${w.patient_id}?tab=heridas`}>{p.full_name}</Link> · {woundType[w.wound_type]} · {w.location}</p></div>
        <div className="flex gap-2"><Link className="btn-ghost" href={`/wounds/${id}/assess?pid=${w.patient_id}`}>Nueva valoración</Link><Link className="btn-ghost" href={`/wounds/${id}/analysis`}>Análisis IA</Link><Link className="btn" href={`/wounds/${id}/photo`}>Añadir fotografía</Link></div>
      </div>

      <section className="space-y-3">
        <h2 className="font-bold">Comparación</h2>
        {compare.length < 2 ? <p className="text-sm text-gray-600">Necesitas al menos dos fotografías con fechas distintas para comparar.</p> : (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">{compare.map((c) => (
            <figure key={c.ph.id} className="rounded-lg border border-line bg-white p-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`/api/photos/${c.ph.id}?variant=thumb`} alt={`Herida, día ${c.real}`} className="aspect-square w-full rounded object-cover" />
              <figcaption className="mt-1 text-sm"><b>Día {c.real}</b> · {fdate(c.ph.taken_at)}{c.target !== c.real && <span className="text-gray-500"> (aprox. día {c.target})</span>}</figcaption>
            </figure>))}</div>)}
      </section>

      <section className="space-y-3">
        <h2 className="font-bold">Cronología fotográfica</h2>
        {photos.length === 0 ? <p className="text-sm text-gray-600">Aún no hay fotografías. Añade la primera para empezar el seguimiento.</p> : (
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-5 lg:grid-cols-8">{photos.map((ph) => (
            <a key={ph.id} href={`/api/photos/${ph.id}?variant=web`} target="_blank" className="block rounded border border-line bg-white p-1">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`/api/photos/${ph.id}?variant=thumb`} alt={`Fotografía del ${fdate(ph.taken_at)}`} className="aspect-square w-full rounded object-cover" />
              <span className="block text-center text-xs">{fdate(ph.taken_at)}</span>
            </a>))}</div>)}
      </section>

      <section className="space-y-3">
        <h2 className="font-bold">Gráficas</h2>
        {delta !== null && <p className="text-sm">Área registrada: de {areas[0].y} a {areas[areas.length - 1].y} cm² ({delta > 0 ? "+" : ""}{delta} %) entre la primera y la última valoración.</p>}
        <div className="grid gap-3 lg:grid-cols-2">
          <LineChart title="Área (cm²)" unit=" cm²" series={[{ name: "Largo × ancho", color: "#0B5FA5", points: areas }]} />
          <LineChart title="Tejidos (%)" yMax={100} unit=" %" series={[
            { name: "Granulación", color: "#1B7F4B", points: pts((a) => a.tissue_granulation_pct) }, { name: "Epitelización", color: "#0B5FA5", points: pts((a) => a.tissue_epithelial_pct) },
            { name: "Fibrina", color: "#B7791F", points: pts((a) => a.tissue_slough_pct) }, { name: "Necrosis", color: "#1F2A37", points: pts((a) => a.tissue_necrosis_pct) }]} />
          <LineChart title="Exudado (0 ninguno · 1 escaso · 2 moderado · 3 abundante)" yMax={3} series={[{ name: "Exudado", color: "#0B5FA5", points: pts((a) => (a.exudate ? EXU[a.exudate] : null)) }]} />
          <LineChart title="Dolor (0-10)" yMax={10} series={[{ name: "Dolor", color: "#B42318", points: pts((a) => a.pain_score) }]} />
        </div>
      </section>
    </div>
  );
}
