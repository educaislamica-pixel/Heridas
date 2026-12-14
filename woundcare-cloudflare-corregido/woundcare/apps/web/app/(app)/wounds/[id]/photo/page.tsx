import Link from "next/link";
import { api } from "@/lib/api";
import { woundType } from "@/lib/labels";
import PhotoCapture from "@/components/PhotoCapture";

export default async function PhotoPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const w = await api<{ patient_id: string; location: string; wound_type: string }>(`/wounds/${id}`);
  const p = await api<{ full_name: string; photo_consent_at?: string }>(`/patients/${w.patient_id}`);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Nueva fotografía</h1>
      <p className="text-sm text-gray-600">{p.full_name} · {woundType[w.wound_type]} · {w.location}</p>
      {p.photo_consent_at ? <PhotoCapture woundId={id} /> : (
        <p className="max-w-lg rounded-lg border border-alert/40 bg-white p-4 text-sm">Falta el consentimiento del paciente para fotografías. <Link className="font-semibold underline" href={`/patients/${w.patient_id}`}>Regístralo en su ficha</Link>.</p>
      )}
    </div>
  );
}
