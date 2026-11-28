import datetime as dt, io, uuid, os, hmac, hashlib, time
from fastapi import BackgroundTasks, APIRouter, Depends, HTTPException, UploadFile, File, Form, Response, Request, Body
from PIL import Image, ImageOps
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from . import models as m, schemas as s, storage, ai, reports
from .core import get_db, current_user, make_token, ENV

r = APIRouter(prefix="/api/v1")
_login_failures: dict[str, list[float]] = {}
AI_ENABLED = os.getenv("AI_ENABLED", "false").strip().lower() == "true"

def audit(db, user, action, entity, entity_id):
    db.add(m.AuditLog(user_id=user["sub"], action=action, entity=entity, entity_id=entity_id))

def own_patient(db, user, pid):
    p = db.get(m.Patient, pid)
    if not p or p.deleted_at or p.owner_id != user["sub"]:
        raise HTTPException(404, "Paciente no encontrado")
    return p

def own_wound(db, user, wid):
    w = db.get(m.Wound, wid)
    if not w:
        raise HTTPException(404, "Herida no encontrada")
    own_patient(db, user, w.patient_id)
    return w

def review_flag(a):  # regla determinista, independiente de la IA
    return bool(a.infection_signs) or (a.pain_score or 0) >= 7 or (a.tissue_necrosis_pct or 0) >= 50

def a_out(a):
    o = s.AssessmentOut.model_validate(a)
    if a.length_cm is not None and a.width_cm is not None:
        o.area_cm2 = round(float(a.length_cm) * float(a.width_cm), 1)
    o.needs_review = review_flag(a)
    return o

@r.post("/auth/dev-login")  # solo desarrollo; en producción lo emite NextAuth
def dev_login(email: str = "dev@local", db: Session = Depends(get_db)):
    if ENV != "dev":
        raise HTTPException(404)
    u = db.scalar(select(m.User).where(m.User.email == email))
    if not u:
        u = m.User(email=email, full_name="Usuario dev", role="nurse")
        db.add(u); db.commit()
    return {"access_token": make_token(u.id, u.role)}

@r.post("/auth/pilot-login")
def pilot_login(payload: dict = Body(...), request: Request = None, db: Session = Depends(get_db)):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    client = request.client.host if request and request.client else "unknown"
    key = f"{client}:{email}"
    now = time.time()
    attempts = [t for t in _login_failures.get(key, []) if now - t < 600]
    _login_failures[key] = attempts
    if len(attempts) >= 8:
        raise HTTPException(429, "Demasiados intentos. Espera 10 minutos.")
    expected_email = os.getenv("PILOT_EMAIL", "").strip().lower()
    encoded = os.getenv("PILOT_PASSWORD_HASH", "")
    valid = False
    try:
        scheme, rounds, salt, digest = encoded.split("$")
        iterations = int(rounds)
        if scheme != "pbkdf2_sha256" or not 200_000 <= iterations <= 2_000_000:
            raise ValueError("Formato de hash no permitido")
        calculated = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations).hex()
        valid = bool(expected_email and email and hmac.compare_digest(email, expected_email)
                     and password and hmac.compare_digest(calculated, digest))
    except (ValueError, TypeError):
        valid = False
    if not valid:
        attempts.append(now)
        _login_failures[key] = attempts
        raise HTTPException(401, "Correo o contraseña incorrectos")
    _login_failures.pop(key, None)
    u = db.scalar(select(m.User).where(m.User.email == expected_email))
    if not u:
        u = m.User(email=expected_email, full_name=os.getenv("PILOT_NAME", "Usuario piloto"), role="nurse")
        db.add(u); db.commit(); db.refresh(u)
    if not u.is_active:
        raise HTTPException(403, "Cuenta desactivada")
    return {"access_token": make_token(u.id, u.role), "email": u.email}

@r.get("/me")
def me(user=Depends(current_user)):
    return user

@r.get("/patients", response_model=list[s.PatientOut])
def list_patients(q: str | None = None, sex: str | None = None, page: int = 1, db: Session = Depends(get_db), user=Depends(current_user)):
    st = select(m.Patient).where(m.Patient.owner_id == user["sub"], m.Patient.deleted_at.is_(None))
    if q: st = st.where(m.Patient.full_name.ilike(f"%{q}%"))
    if sex: st = st.where(m.Patient.sex == sex)
    rows = db.scalars(st.order_by(m.Patient.full_name).limit(50).offset((page - 1) * 50)).all()
    out = []
    for p in rows:
        o = s.PatientOut.model_validate(p)
        o.active_wounds = db.scalar(select(func.count()).select_from(m.Wound).where(m.Wound.patient_id == p.id, m.Wound.status.in_(["active", "monitoring"])))
        out.append(o)
    return out

@r.post("/patients", response_model=s.PatientOut, status_code=201)
def create_patient(b: s.PatientIn, db: Session = Depends(get_db), user=Depends(current_user)):
    p = m.Patient(owner_id=user["sub"], **b.model_dump(exclude_none=True))
    db.add(p); db.flush(); audit(db, user, "create", "patient", p.id); db.commit()
    return p

@r.get("/patients/{pid}", response_model=s.PatientOut)
def get_patient(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    p = own_patient(db, user, pid); audit(db, user, "read", "patient", pid); db.commit()
    return p

@r.patch("/patients/{pid}", response_model=s.PatientOut)
def patch_patient(pid: str, b: s.PatientPatch, db: Session = Depends(get_db), user=Depends(current_user)):
    p = own_patient(db, user, pid)
    for k, v in b.model_dump(exclude_unset=True).items(): setattr(p, k, v)
    audit(db, user, "update", "patient", pid); db.commit()
    return p

@r.delete("/patients/{pid}", status_code=204)
def delete_patient(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    p = own_patient(db, user, pid)
    p.deleted_at = dt.datetime.now(dt.timezone.utc)  # baja lógica
    audit(db, user, "delete", "patient", pid); db.commit()

@r.get("/patients/{pid}/wounds", response_model=list[s.WoundOut])
def list_wounds(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    own_patient(db, user, pid)
    return db.scalars(select(m.Wound).where(m.Wound.patient_id == pid)).all()

@r.post("/patients/{pid}/wounds", response_model=s.WoundOut, status_code=201)
def create_wound(pid: str, b: s.WoundIn, db: Session = Depends(get_db), user=Depends(current_user)):
    own_patient(db, user, pid)
    w = m.Wound(patient_id=pid, **b.model_dump(exclude_none=True))
    db.add(w); db.flush(); audit(db, user, "create", "wound", w.id); db.commit()
    return w

@r.get("/wounds/{wid}/assessments", response_model=list[s.AssessmentOut])
def list_assessments(wid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    own_wound(db, user, wid)
    rows = db.scalars(select(m.Assessment).where(m.Assessment.wound_id == wid).order_by(m.Assessment.assessed_at)).all()
    return [a_out(a) for a in rows]

@r.post("/wounds/{wid}/assessments", response_model=s.AssessmentOut, status_code=201)
def create_assessment(wid: str, b: s.AssessmentIn, db: Session = Depends(get_db), user=Depends(current_user)):
    own_wound(db, user, wid)
    a = m.Assessment(wound_id=wid, assessed_by=user["sub"], **b.model_dump(exclude_none=True))
    db.add(a); db.flush(); audit(db, user, "create", "assessment", a.id); db.commit()
    return a_out(a)

@r.get("/dashboard/summary")
def summary(db: Session = Depends(get_db), user=Depends(current_user)):
    pids = select(m.Patient.id).where(m.Patient.owner_id == user["sub"], m.Patient.deleted_at.is_(None))
    wq = select(func.count()).select_from(m.Wound).where(m.Wound.patient_id.in_(pids))
    return {
        "active_patients": db.scalar(select(func.count()).select_from(pids.subquery())),
        "wounds_total": db.scalar(wq),
        "wounds_monitoring": db.scalar(wq.where(m.Wound.status.in_(["active", "monitoring"]))),
    }

@r.get("/dashboard/recent-assessments")
def recent(db: Session = Depends(get_db), user=Depends(current_user)):
    rows = db.execute(
        select(m.Assessment, m.Wound, m.Patient)
        .join(m.Wound, m.Assessment.wound_id == m.Wound.id)
        .join(m.Patient, m.Wound.patient_id == m.Patient.id)
        .where(m.Patient.owner_id == user["sub"], m.Patient.deleted_at.is_(None))
        .order_by(m.Assessment.assessed_at.desc()).limit(8)).all()
    return [{"patient_id": p.id, "patient": p.full_name, "wound_type": w.wound_type, "location": w.location,
             "assessed_at": a.assessed_at, "needs_review": review_flag(a)} for a, w, p in rows]

@r.get("/dashboard/alerts")
def alerts(db: Session = Depends(get_db), user=Depends(current_user)):
    ws = db.execute(select(m.Wound, m.Patient).join(m.Patient, m.Wound.patient_id == m.Patient.id)
        .where(m.Patient.owner_id == user["sub"], m.Patient.deleted_at.is_(None), m.Wound.status.in_(["active", "monitoring"]))).all()
    out = []
    for w, p in ws:
        a = db.scalar(select(m.Assessment).where(m.Assessment.wound_id == w.id).order_by(m.Assessment.assessed_at.desc()).limit(1))
        if a and review_flag(a):
            out.append({"patient_id": p.id, "patient": p.full_name, "location": w.location})
    return out

@r.get("/wounds/{wid}", response_model=s.WoundOut)
def get_wound(wid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    return own_wound(db, user, wid)

def _jpeg(img, size, q):
    i = img.copy(); i.thumbnail((size, size))
    b = io.BytesIO(); i.save(b, "JPEG", quality=q, optimize=True)  # sin EXIF
    return b.getvalue()

@r.post("/wounds/{wid}/photos", response_model=s.PhotoOut, status_code=201)
async def upload_photo(wid: str, file: UploadFile = File(...), taken_at: str | None = Form(None), has_scale_marker: bool = Form(False),
                       assessment_id: str | None = Form(None), db: Session = Depends(get_db), user=Depends(current_user)):
    w = own_wound(db, user, wid); p = own_patient(db, user, w.patient_id)
    if not p.photo_consent_at:
        raise HTTPException(409, "Registra el consentimiento del paciente antes de añadir fotografías")
    raw = await file.read()
    if len(raw) > 25_000_000:
        raise HTTPException(413, "La imagen supera 25 MB")
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    except Exception:
        raise HTTPException(400, "El archivo no es una imagen válida")
    clean = io.BytesIO(); img.save(clean, "JPEG", quality=92, optimize=True)
    safe_original = clean.getvalue()
    base = f"{p.id}/{wid}/{uuid.uuid4()}"
    orig = f"{base}/original.jpg"
    storage.put(orig, safe_original, "image/jpeg")              # JPEG re-guardado sin metadatos EXIF/GPS
    storage.put(f"{base}/web.jpg", _jpeg(img, 1600, 82), "image/jpeg")
    storage.put(f"{base}/thumb.jpg", _jpeg(img, 400, 75), "image/jpeg")
    try:
        when = dt.datetime.fromisoformat(taken_at.replace("Z", "+00:00")) if taken_at else dt.datetime.now(dt.timezone.utc)
    except ValueError:
        raise HTTPException(422, "Fecha de captura no válida")
    ph = m.Photo(wound_id=wid, assessment_id=assessment_id or None, blob_original=orig, blob_web=f"{base}/web.jpg", blob_thumb=f"{base}/thumb.jpg",
                 content_type="image/jpeg", taken_at=when, width_px=img.width, height_px=img.height, size_bytes=len(safe_original),
                 has_scale_marker=has_scale_marker, uploaded_by=user["sub"])
    db.add(ph); db.flush(); audit(db, user, "create", "photo", ph.id); db.commit()
    return ph

@r.get("/wounds/{wid}/photos", response_model=list[s.PhotoOut])
def list_photos(wid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    own_wound(db, user, wid)
    return db.scalars(select(m.Photo).where(m.Photo.wound_id == wid).order_by(m.Photo.taken_at)).all()

@r.get("/photos/{pid}/file")
def photo_file(pid: str, variant: str = "web", db: Session = Depends(get_db), user=Depends(current_user)):
    ph = db.get(m.Photo, pid)
    if not ph: raise HTTPException(404)
    own_wound(db, user, ph.wound_id)
    path = {"web": ph.blob_web, "thumb": ph.blob_thumb, "original": ph.blob_original}.get(variant)
    if not path: raise HTTPException(422, "Variante no válida")
    audit(db, user, "read", "photo", pid); db.commit()
    return Response(storage.get(path), media_type=ph.content_type if variant == "original" else "image/jpeg",
                    headers={"Cache-Control": "private, max-age=300"})

def own_photo(db, user, pid):
    ph = db.get(m.Photo, pid)
    if not ph: raise HTTPException(404, "Fotografía no encontrada")
    w = own_wound(db, user, ph.wound_id)
    return ph, w

@r.post("/photos/{pid}/analyses", response_model=s.AnalysisOut, status_code=201)
def request_analysis(pid: str, bg: BackgroundTasks, assessment_id: str | None = None, db: Session = Depends(get_db), user=Depends(current_user)):
    if not AI_ENABLED:
        raise HTTPException(403, "El análisis externo con IA está desactivado en esta prueba piloto")
    ph, w = own_photo(db, user, pid); p = own_patient(db, user, w.patient_id)
    a = db.get(m.Assessment, assessment_id) if assessment_id else db.scalar(
        select(m.Assessment).where(m.Assessment.wound_id == w.id).order_by(m.Assessment.assessed_at.desc()).limit(1))
    if not a or a.wound_id != w.id:
        raise HTTPException(409, "Registra una valoración de la herida antes de solicitar el análisis")
    try: prov = ai.get_provider()
    except RuntimeError as e: raise HTTPException(503, str(e))
    an = m.AIAnalysis(photo_id=pid, assessment_id=a.id, requested_by=user["sub"], provider=prov.name, prompt_version=ai.PROMPT_VERSION,
                      input_snapshot=ai.build_input(p, w, a))
    db.add(an); db.flush(); audit(db, user, "create", "ai_analysis", an.id); db.commit()
    bg.add_task(ai.run_analysis, an.id)
    return an

@r.get("/photos/{pid}/analyses", response_model=list[s.AnalysisOut])
def list_analyses(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    own_photo(db, user, pid)
    return db.scalars(select(m.AIAnalysis).where(m.AIAnalysis.photo_id == pid).order_by(m.AIAnalysis.created_at.desc())).all()

@r.get("/analyses/{aid}", response_model=s.AnalysisOut)
def get_analysis(aid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    an = db.get(m.AIAnalysis, aid)
    if not an: raise HTTPException(404)
    own_photo(db, user, an.photo_id)
    return an

@r.post("/analyses/{aid}/feedback", response_model=s.AnalysisOut)
def feedback(aid: str, b: s.FeedbackIn, db: Session = Depends(get_db), user=Depends(current_user)):
    an = get_analysis(aid, db, user)
    an.professional_rating, an.professional_decision, an.professional_notes = b.rating, b.decision, b.notes
    audit(db, user, "feedback", "ai_analysis", aid); db.commit()
    return an

@r.post("/reports", response_model=s.ReportOut, status_code=201)
def create_report(b: s.ReportIn, db: Session = Depends(get_db), user=Depends(current_user)):
    w = own_wound(db, user, b.wound_id); p = own_patient(db, user, w.patient_id)
    ok = lambda d: (not b.period_start or d.date() >= b.period_start) and (not b.period_end or d.date() <= b.period_end)
    asm = [a for a in db.scalars(select(m.Assessment).where(m.Assessment.wound_id == w.id).order_by(m.Assessment.assessed_at)) if ok(a.assessed_at)]
    phs = [x for x in db.scalars(select(m.Photo).where(m.Photo.wound_id == w.id).order_by(m.Photo.taken_at)) if ok(x.taken_at)]
    ans = []
    if b.include_ai:  # solo análisis completados y validados (aceptados o con cambios) por el profesional
        ans = [x for x in db.scalars(select(m.AIAnalysis).join(m.Photo, m.AIAnalysis.photo_id == m.Photo.id).where(
            m.Photo.wound_id == w.id, m.AIAnalysis.status == "completed", m.AIAnalysis.professional_decision.in_(["accepted", "edited"])).order_by(m.AIAnalysis.created_at)) if ok(x.created_at)]
    author = db.get(m.User, user["sub"]).full_name
    pdf = reports.build(p, w, author, asm, phs, ans, (b.period_start, b.period_end))
    ver = db.scalar(select(func.count()).select_from(m.Report).where(m.Report.wound_id == w.id)) + 1
    path = f"{p.id}/reports/{w.id}/informe-v{ver}.pdf"; storage.put(path, pdf, "application/pdf")
    rep = m.Report(patient_id=p.id, wound_id=w.id, generated_by=user["sub"], period_start=b.period_start, period_end=b.period_end, blob_path=path, version=ver)
    db.add(rep); db.flush(); audit(db, user, "create", "report", rep.id); db.commit()
    return rep

@r.get("/patients/{pid}/reports", response_model=list[s.ReportOut])
def list_reports(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    own_patient(db, user, pid)
    return db.scalars(select(m.Report).where(m.Report.patient_id == pid).order_by(m.Report.created_at.desc())).all()

@r.get("/reports/{rid}/download")
def download_report(rid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    rep = db.get(m.Report, rid)
    if not rep: raise HTTPException(404)
    own_patient(db, user, rep.patient_id); audit(db, user, "read", "report", rid); db.commit()
    return Response(storage.get(rep.blob_path), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="informe-v{rep.version}.pdf"'})
