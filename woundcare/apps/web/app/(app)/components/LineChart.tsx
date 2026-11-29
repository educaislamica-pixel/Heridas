export type Series = { name: string; color: string; points: { t: number; y: number }[] };
const DASH = ["", "6 3", "2 3", "8 3 2 3"];

export default function LineChart({ title, series, yMax, unit = "" }: { title: string; series: Series[]; yMax?: number; unit?: string }) {
  const all = series.flatMap((s) => s.points);
  if (all.length === 0) return <section className="rounded-lg border border-line bg-white p-4"><h3 className="font-semibold">{title}</h3><p className="mt-2 text-sm text-gray-600">Sin datos todavía.</p></section>;
  const W = 420, H = 170, L = 34, R = 10, T = 10, B = 22;
  const t0 = Math.min(...all.map((p) => p.t)), t1 = Math.max(...all.map((p) => p.t));
  const top = yMax ?? Math.max(1, ...all.map((p) => p.y)) * 1.1;
  const x = (t: number) => L + (t1 === t0 ? (W - L - R) / 2 : ((t - t0) / (t1 - t0)) * (W - L - R));
  const y = (v: number) => T + (1 - v / top) * (H - T - B);
  const d = (t: number) => new Date(t).toLocaleDateString("es-ES", { day: "2-digit", month: "2-digit" });
  return (
    <section className="rounded-lg border border-line bg-white p-4">
      <h3 className="font-semibold">{title}</h3>
      <svg viewBox={`0 0 ${W} ${H}`} className="mt-2 w-full" role="img" aria-label={title}>
        {[0, top / 2, top].map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="#D9DEE3" /><text x={L - 4} y={y(v) + 4} fontSize="10" textAnchor="end" fill="#6B7280">{Math.round(v * 10) / 10}</text></g>)}
        <text x={L} y={H - 6} fontSize="10" fill="#6B7280">{d(t0)}</text>
        {t1 !== t0 && <text x={W - R} y={H - 6} fontSize="10" textAnchor="end" fill="#6B7280">{d(t1)}</text>}
        {series.map((s, i) => (
          <g key={s.name}>
            <polyline fill="none" stroke={s.color} strokeWidth="2" strokeDasharray={DASH[i % 4]} points={s.points.map((p) => `${x(p.t)},${y(p.y)}`).join(" ")} />
            {s.points.map((p, j) => <circle key={j} cx={x(p.t)} cy={y(p.y)} r="3" fill={s.color}><title>{`${s.name}: ${p.y}${unit} (${d(p.t)})`}</title></circle>)}
          </g>))}
      </svg>
      {series.length > 1 && <ul className="mt-1 flex flex-wrap gap-x-4 text-xs">{series.map((s, i) => <li key={s.name} className="flex items-center gap-1"><svg width="22" height="8"><line x1="0" x2="22" y1="4" y2="4" stroke={s.color} strokeWidth="2" strokeDasharray={DASH[i % 4]} /></svg>{s.name}</li>)}</ul>}
    </section>
  );
}
