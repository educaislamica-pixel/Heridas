"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";

export default function PhotoCapture({ woundId }: { woundId: string }) {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const [when, setWhen] = useState(new Date());
  const [scale, setScale] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  function pick(f: File | undefined, camera: boolean) {
    if (!f) return;
    if (url) URL.revokeObjectURL(url);
    setFile(f); setUrl(URL.createObjectURL(f)); setErr("");
    setWhen(camera ? new Date() : new Date(f.lastModified));
  }
  async function send() {
    if (!file) return;
    setBusy(true); setErr("");
    const fd = new FormData();
    fd.append("file", file); fd.append("taken_at", when.toISOString()); fd.append("has_scale_marker", String(scale));
    const r = await fetch(`/api/wounds/${woundId}/photos`, { method: "POST", body: fd });
    if (r.ok) { router.push(`/wounds/${woundId}/evolution`); return; }
    const j = await r.json().catch(() => null);
    setErr(typeof j?.detail === "string" ? j.detail : "No se pudo guardar la fotografía. Inténtalo de nuevo.");
    setBusy(false);
  }
  return (
    <div className="max-w-lg space-y-4">
      <div className="flex flex-wrap gap-3">
        <label className="btn cursor-pointer">Hacer fotografía<input type="file" accept="image/*" capture="environment" className="sr-only" onChange={(e) => pick(e.target.files?.[0], true)} /></label>
        <label className="btn-ghost cursor-pointer">Subir imagen<input type="file" accept="image/*" className="sr-only" onChange={(e) => pick(e.target.files?.[0], false)} /></label>
      </div>
      {url ? (
        <div className="space-y-3 rounded-lg border border-line bg-white p-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={url} alt="Vista previa de la fotografía" className="max-h-96 w-full rounded object-contain" />
          <p className="text-sm text-gray-600">{when.toLocaleDateString("es-ES")} {when.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })} · {(file!.size / 1048576).toFixed(1)} MB (se guardará una copia comprimida para consulta)</p>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={scale} onChange={(e) => setScale(e.target.checked)} /> La foto incluye regla o marcador de escala</label>
          {err && <p role="alert" className="text-sm text-alert">{err}</p>}
          <button className="btn" disabled={busy} onClick={send}>{busy ? "Guardando…" : "Guardar fotografía"}</button>
        </div>
      ) : <p className="text-sm text-gray-600">Elige una opción para ver la vista previa antes de guardar.</p>}
    </div>
  );
}
