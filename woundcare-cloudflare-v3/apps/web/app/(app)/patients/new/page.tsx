import { redirect } from "next/navigation";
import { api } from "@/lib/api";
import { list } from "@/lib/labels";

async function create(f: FormData) {
  "use server";
  const p = await api<{ id: string }>("/patients", { method: "POST", body: JSON.stringify({
    full_name: f.get("full_name"), birth_date: f.get("birth_date"), sex: f.get("sex"),
    main_diagnosis: f.get("main_diagnosis") || undefined, comorbidities: list(f.get("comorbidities")), allergies: list(f.get("allergies")),
    relevant_history: f.get("relevant_history") || undefined, photo_consent_at: f.get("consent") ? new Date().toISOString() : undefined }) });
  redirect(`/patients/${p.id}`);
}

export default function NewPatient() {
  return (
    <form action={create} className="max-w-2xl space-y-4">
      <h1 className="text-2xl font-bold">Crear paciente</h1>
      <label className="block text-sm font-semibold">Código o iniciales del paciente (no uses el nombre real)<input name="full_name" required placeholder="P-001" className="field mt-1" /></label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm font-semibold">Fecha de nacimiento<input type="date" name="birth_date" required className="field mt-1" /></label>
        <label className="block text-sm font-semibold">Sexo<select name="sex" className="field mt-1"><option value="female">Mujer</option><option value="male">Hombre</option><option value="other">Otro</option><option value="unknown">No indicado</option></select></label>
      </div>
      <label className="block text-sm font-semibold">Diagnóstico principal<input name="main_diagnosis" className="field mt-1" /></label>
      <label className="block text-sm font-semibold">Comorbilidades (separadas por comas)<input name="comorbidities" className="field mt-1" /></label>
      <label className="block text-sm font-semibold">Alergias (separadas por comas)<input name="allergies" className="field mt-1" /></label>
      <label className="block text-sm font-semibold">Antecedentes relevantes<textarea name="relevant_history" rows={3} className="field mt-1" /></label>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="consent" /> El paciente ha dado consentimiento para fotografías y tratamiento de datos</label>
      <button className="btn">Guardar paciente</button>
    </form>
  );
}
