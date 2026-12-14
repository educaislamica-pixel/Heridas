import os, re, json, base64, datetime as dt
import httpx
from pydantic import BaseModel
from . import models as m, storage
from .core import SessionLocal, ENV

PROMPT_VERSION = "v1"
DISCLAIMER = "La decisión clínica final corresponde al profesional sanitario."
SYSTEM = """Eres un asistente de apoyo a la documentación clínica de heridas para una enfermera. No eres médico ni sustituyes el juicio clínico.
Reglas:
- Describe lo que se observa en la imagen de forma objetiva y neutra. No emitas diagnósticos definitivos ni afirmes causas; usa expresiones como "se observa", "compatible con", "podría indicar".
- Indica siempre tu incertidumbre y las limitaciones de la imagen (iluminación, enfoque, ausencia de escala, ángulo).
- Combina la imagen con los datos clínicos aportados; si no concuerdan, dilo.
- No recomiendes fármacos, antibióticos ni dosis. Puedes proponer cuidados generales de enfermería como opciones a valorar por el profesional (limpieza, manejo del exudado, descarga de presión, valoración de desbridamiento, control del dolor).
- Si hay signos de alarma (infección sistémica, isquemia, necrosis extensa, exposición de hueso o tendón, dolor desproporcionado, celulitis extendida), inclúyelo en requires_professional_review.
- Responde solo con un objeto JSON en español con exactamente estas claves: objective_description (string), visual_findings (lista de strings), risks (lista de strings), expected_evolution (string), care_recommendations (lista de strings), requires_professional_review (lista de strings), image_quality_notes (string)."""

class AIOutput(BaseModel):
    objective_description: str
    visual_findings: list[str] = []
    risks: list[str] = []
    expected_evolution: str = ""
    care_recommendations: list[str] = []
    requires_professional_review: list[str] = []
    image_quality_notes: str = ""

DIAG = re.compile(r"(el diagn[oó]stico (es|definitivo)|se diagnostica|diagn[oó]stico confirmado|est[aá] infectad|tiene una infecci[oó]n|padece|sufre de|se trata de una? (infecci|celulitis|osteomielitis)|es una? (infecci|celulitis|osteomielitis))", re.I)
DOSE = re.compile(r"(\b\d+([.,]\d+)?\s?(mg|mcg|µg|ug|UI)\b|\bdosis\b|\bposolog)", re.I)

def check(out: AIOutput) -> str | None:
    text = json.dumps(out.model_dump(), ensure_ascii=False)
    if DIAG.search(text): return "lenguaje diagnóstico definitivo"
    if DOSE.search(text): return "menciona dosis o posología"
    return None

def system_alerts(data: dict, scale: bool) -> list[str]:
    v, out = data["valoracion"], []
    if v.get("signos_infeccion"): out.append("Signos de infección marcados en la valoración.")
    if (v.get("dolor_0_10") or 0) >= 7: out.append("Dolor ≥ 7/10.")
    if (v.get("tejido_pct") or {}).get("necrosis") and v["tejido_pct"]["necrosis"] >= 50: out.append("Necrosis ≥ 50 % del lecho.")
    if not scale: out.append("La fotografía no incluye marcador de escala: no usar para medir.")
    return out

def build_input(p, w, a) -> dict:  # pseudonimizado: sin nombre, fecha de nacimiento ni observaciones libres
    f = lambda x: None if x is None else float(x)
    today = dt.date.today()
    age = today.year - p.birth_date.year - ((today.month, today.day) < (p.birth_date.month, p.birth_date.day))
    return {"paciente": {"edad_anios": age, "sexo": p.sex, "comorbilidades": p.comorbidities, "alergias": p.allergies},
            "herida": {"tipo": w.wound_type, "localizacion": w.location, "clasificacion": w.classification},
            "valoracion": {"fecha": a.assessed_at.date().isoformat(), "largo_cm": f(a.length_cm), "ancho_cm": f(a.width_cm), "profundidad_cm": f(a.depth_cm),
                           "exudado": a.exudate, "dolor_0_10": a.pain_score, "signos_infeccion": a.infection_signs, "apósito": a.dressing_used,
                           "tejido_pct": {"granulacion": a.tissue_granulation_pct, "epitelizacion": a.tissue_epithelial_pct, "fibrina": a.tissue_slough_pct, "necrosis": a.tissue_necrosis_pct}}}

class Azure:
    name = "azure-openai"
    def __init__(self): self.model = os.environ["AZURE_OPENAI_DEPLOYMENT"]
    def analyze(self, image: bytes, data: dict) -> str:
        body = {"model": self.model, "response_format": {"type": "json_object"}, "max_completion_tokens": 4000, "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [{"type": "text", "text": "Datos clínicos (pseudonimizados):\n" + json.dumps(data, ensure_ascii=False)},
                                         {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(image).decode()}}]}]}
        r = httpx.post(os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/chat/completions", headers={"api-key": os.environ["AZURE_OPENAI_API_KEY"]}, json=body, timeout=120)
        r.raise_for_status(); j = r.json(); self.model = j.get("model") or self.model
        return j["choices"][0]["message"]["content"]

class Mock:  # solo desarrollo: permite probar el flujo sin credenciales
    name, model = "mock", "mock-1"
    def analyze(self, image: bytes, data: dict) -> str:
        return json.dumps({"objective_description": "[RESULTADO DE PRUEBA, no generado por un modelo real] Herida con los datos clínicos indicados.",
            "visual_findings": ["Contenido de ejemplo."], "risks": ["Contenido de ejemplo."], "expected_evolution": "Contenido de ejemplo.",
            "care_recommendations": ["Contenido de ejemplo."], "requires_professional_review": ["Contenido de ejemplo."], "image_quality_notes": "Contenido de ejemplo."}, ensure_ascii=False)

def get_provider():
    if all(os.getenv(k) for k in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_DEPLOYMENT")): return Azure()
    if ENV == "dev": return Mock()
    raise RuntimeError("Azure OpenAI no está configurado")

def run_analysis(aid: str):
    with SessionLocal() as db:
        a = db.get(m.AIAnalysis, aid); a.status = "running"; db.commit()
        try:
            ph = db.get(m.Photo, a.photo_id)
            prov = get_provider(); raw = prov.analyze(storage.get(ph.blob_web), a.input_snapshot)
            a.raw_output, a.model_version = raw, prov.model
            out = AIOutput.model_validate(json.loads(re.sub(r"^```(json)?|```$", "", raw.strip()).strip()))
            bad = check(out)
            if bad: a.status, a.error = "blocked", f"Bloqueado por el filtro de seguridad: {bad}"
            else:
                a.output = {**out.model_dump(), "disclaimer": DISCLAIMER, "system_alerts": system_alerts(a.input_snapshot, ph.has_scale_marker)}
                a.status = "completed"
        except Exception as e:
            a.status, a.error = "failed", f"{type(e).__name__}: {str(e)[:250]}"
        a.completed_at = dt.datetime.now(dt.timezone.utc); db.commit()
