import Link from "next/link";
import { api } from "@/lib/api";
import { woundType, fdate } from "@/lib/labels";
type Recent = { patient_id: string; patient: string; wound_type: string; location: string; assessed_at: string; needs_review: boolean };

export default async function Dashboard() {
  const [sum, recent, alerts] = await Promise.all([
    api<{ active_patients: number; wounds_total: number; wounds_monitoring: number }>("/dashboard/summary"),
    api<Recent[]>("/dashboard/recent-assessments"),
    api<{ patient_id: string; patient: string; location: string }[]>("/dashboard/alerts"),
  ]);
  const kpi = [["Pacientes activos", sum.active_patients], ["Heridas registradas", sum.wounds_total], ["Heridas en seguimiento", sum.wounds_monitoring], ["Alertas de revisión", alerts.length]];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Actividad clínica</h1>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {kpi.map(([l, v]) => <div key={l} className="rounded-lg border border-line bg-white p-4"><p className="text-3xl font-bold text-brand-dark">{v}</p><p className="text-sm text-gray-600">{l}</p></div>)}
      </div>
      {alerts.length > 0 && (
        <section className="rounded-lg border border-alert/40 bg-white p-4">
          <h2 className="font-bold text-alert">Requieren revisión</h2>
          <ul className="mt-2 text-sm">{alerts.map((a, i) => <li key={i}><Link className="underline" href={`/patients/${a.patient_id}`}>{a.patient}</Link> · {a.location}</li>)}</ul>
        </section>
      )}
      <section className="rounded-lg border border-line bg-white">
        <h2 className="border-b border-line p-4 font-bold">Últimas valoraciones</h2>
        {recent.length === 0 ? <p className="p-4 text-sm text-gray-600">Aún no hay valoraciones. Crea un paciente y registra su primera herida.</p> : (
          <div className="overflow-x-auto"><table className="w-full text-left text-sm">
            <thead className="bg-mist text-gray-600"><tr><th className="p-3">Paciente</th><th className="p-3">Tipo de herida</th><th className="p-3">Fecha valoración</th><th className="p-3">Estado</th></tr></thead>
            <tbody>{recent.map((r, i) => (
              <tr key={i} className="border-t border-line">
                <td className="p-3"><Link className="font-semibold text-brand-dark" href={`/patients/${r.patient_id}`}>{r.patient}</Link></td>
                <td className="p-3">{woundType[r.wound_type]} · {r.location}</td><td className="p-3">{fdate(r.assessed_at)}</td>
                <td className="p-3">{r.needs_review ? <span className="chip bg-red-100 text-alert">Revisar</span> : <span className="chip bg-green-100 text-ok">Sin alertas</span>}</td>
              </tr>))}</tbody>
          </table></div>)}
      </section>
    </div>
  );
}
