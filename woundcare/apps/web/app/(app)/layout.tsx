import Link from "next/link";
import SignOut from "@/components/SignOut";
const nav = [["/", "Inicio"], ["/patients", "Pacientes"], ["/patients/new", "Nuevo paciente"]];
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen md:grid md:grid-cols-[220px_1fr]">
      <aside className="hidden border-r border-line bg-white p-5 md:block">
        <p className="mb-6 text-lg font-bold text-brand-dark">Asistente de heridas</p>
        <nav className="space-y-1">{nav.map(([h, t]) => <Link key={h} href={h} className="block rounded-md px-3 py-2 text-sm font-semibold hover:bg-brand-soft">{t}</Link>)}</nav>
        <div className="mt-8"><SignOut /></div>
      </aside>
      <main className="p-4 pb-24 md:p-8">{children}</main>
      <nav className="fixed inset-x-0 bottom-0 grid grid-cols-3 border-t border-line bg-white md:hidden">
        {nav.map(([h, t]) => <Link key={h} href={h} className="py-3 text-center text-xs font-semibold">{t}</Link>)}
      </nav>
    </div>
  );
}
