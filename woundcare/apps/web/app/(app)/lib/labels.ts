export const woundType: Record<string, string> = { upp: "UPP", uv: "UV", uap: "UAP", diabetic_foot: "Pie diabético", surgical: "Quirúrgica", traumatic: "Traumática", other: "Otra" };
export const sex: Record<string, string> = { female: "Mujer", male: "Hombre", other: "Otro", unknown: "No indicado" };
export const status: Record<string, string> = { active: "Activa", monitoring: "En seguimiento", healed: "Cicatrizada", referred: "Derivada", closed: "Cerrada" };
export const age = (d: string) => Math.floor((Date.now() - new Date(d).getTime()) / 31557600000);
export const fdate = (d: string) => new Date(d).toLocaleDateString("es-ES");
export const list = (s: FormDataEntryValue | null) => String(s ?? "").split(",").map((x) => x.trim()).filter(Boolean);
export const num = (v: FormDataEntryValue | null) => (v === null || v === "" ? undefined : Number(v));
