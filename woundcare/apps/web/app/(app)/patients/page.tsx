import Link from "next/link";
import { api } from "@/lib/api";
import { sex, age, fdate } from "@/lib/labels";
type P = { id: string; full_name: string; birth_date: string; sex: string; main_diagnosis?: string; admission_date: string; active_wounds: number };

export default async function Patients({ searchParams }: { searchParams: Promise<{ q?: string; sex?: string }> }) {
  const { q = "", sex: sx = "" } = await searchParams;
  const rows = await api<P[]>(`/patients?q=${encodeURIComponent(q)}${sx ? `&sex=${sx}` : ""}`);
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h1 className="text-2xl font-bold">Pacientes</h1><Link href="/patients/new" className="btn">Crear paciente</Link></div>
      <form className="flex flex-wrap gap-2">
        <input name="q" defaultValue={q} placeholder="Buscar por código" className="field max-w-xs" />
        <select name="sex" defaultValue={sx} className="field max-w-[10rem]"><option value="">Todos</option>{Object.entries(sex).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <button className="btn-ghost">Buscar</button>
      </form>
      <div className="overflow-x-auto rounded-lg border border-line bg-white"><table className="w-full text-left text-sm">
        <thead className="bg-mist text-gray-600"><tr><th className="p-3">Paciente</th><th className="p-3">Edad</th><th className="p-3">Sexo</th><th className="p-3">Diagnóstico principal</th><th className="p-3">Fecha alta</th><th className="p-3">Heridas activas</th></tr></thead>
        <tbody>{rows.map((p) => (
          <tr key={p.id} className="border-t border-line">
            <td className="p-3"><Link className="font-semibold text-brand-dark" href={`/patients/${p.id}`}>{p.full_name}</Link></td>
            <td className="p-3">{age(p.birth_date)}</td><td className="p-3">{sex[p.sex]}</td><td className="p-3">{p.main_diagnosis ?? "—"}</td><td className="p-3">{fdate(p.admission_date)}</td><td className="p-3">{p.active_wounds}</td>
          </tr>))}
          {rows.length === 0 && <tr><td colSpan={6} className="p-4 text-gray-600">No hay pacientes con esos criterios.</td></tr>}
        </tbody></table></div>
    </div>
  );
}
