import uuid, datetime as dt
from sqlalchemy import String, Text, Date, DateTime, Boolean, ForeignKey, Numeric, SmallInteger, JSON, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from .core import Base

def _id(): return mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
def _now(): return mapped_column(DateTime(timezone=True), server_default=func.now())

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = _id()
    email: Mapped[str] = mapped_column(String, unique=True)
    full_name: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="nurse")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = _now()

class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[str] = _id()
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    full_name: Mapped[str] = mapped_column(String)
    birth_date: Mapped[dt.date] = mapped_column(Date)
    sex: Mapped[str] = mapped_column(String)
    main_diagnosis: Mapped[str | None] = mapped_column(Text)
    comorbidities: Mapped[list] = mapped_column(JSON, default=list)
    allergies: Mapped[list] = mapped_column(JSON, default=list)
    relevant_history: Mapped[str | None] = mapped_column(Text)
    photo_consent_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    admission_date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    deleted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[dt.datetime] = _now()

class Wound(Base):
    __tablename__ = "wounds"
    id: Mapped[str] = _id()
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    location: Mapped[str] = mapped_column(String)
    location_detail: Mapped[str | None] = mapped_column(String)
    wound_type: Mapped[str] = mapped_column(String)  # upp|uv|uap|diabetic_foot|surgical|traumatic|other
    classification: Mapped[str | None] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="active")
    onset_date: Mapped[dt.date | None] = mapped_column(Date)
    created_at: Mapped[dt.datetime] = _now()

class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[str] = _id()
    wound_id: Mapped[str] = mapped_column(ForeignKey("wounds.id"), index=True)
    assessed_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    assessed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc))
    length_cm: Mapped[float | None] = mapped_column(Numeric(5, 1))
    width_cm: Mapped[float | None] = mapped_column(Numeric(5, 1))
    depth_cm: Mapped[float | None] = mapped_column(Numeric(5, 1))
    exudate: Mapped[str | None] = mapped_column(String)
    tissue_granulation_pct: Mapped[int | None] = mapped_column(SmallInteger)
    tissue_epithelial_pct: Mapped[int | None] = mapped_column(SmallInteger)
    tissue_slough_pct: Mapped[int | None] = mapped_column(SmallInteger)
    tissue_necrosis_pct: Mapped[int | None] = mapped_column(SmallInteger)
    pain_score: Mapped[int | None] = mapped_column(SmallInteger)
    infection_signs: Mapped[bool | None] = mapped_column(Boolean)
    dressing_used: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(String(36))
    action: Mapped[str] = mapped_column(String)
    entity: Mapped[str] = mapped_column(String)
    entity_id: Mapped[str | None] = mapped_column(String(36))
    at: Mapped[dt.datetime] = _now()

class Photo(Base):
    __tablename__ = "photos"
    id: Mapped[str] = _id()
    wound_id: Mapped[str] = mapped_column(ForeignKey("wounds.id"), index=True)
    assessment_id: Mapped[str | None] = mapped_column(ForeignKey("assessments.id"))
    blob_original: Mapped[str] = mapped_column(String)
    blob_web: Mapped[str] = mapped_column(String)
    blob_thumb: Mapped[str] = mapped_column(String)
    content_type: Mapped[str] = mapped_column(String, default="image/jpeg")
    taken_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    width_px: Mapped[int | None] = mapped_column()
    height_px: Mapped[int | None] = mapped_column()
    size_bytes: Mapped[int | None] = mapped_column()
    has_scale_marker: Mapped[bool] = mapped_column(Boolean, default=False)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[dt.datetime] = _now()

class AIAnalysis(Base):
    __tablename__ = "ai_analyses"
    id: Mapped[str] = _id()
    photo_id: Mapped[str] = mapped_column(ForeignKey("photos.id"), index=True)
    assessment_id: Mapped[str | None] = mapped_column(ForeignKey("assessments.id"))
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    provider: Mapped[str] = mapped_column(String)
    model_version: Mapped[str] = mapped_column(String, default="pending")
    prompt_version: Mapped[str] = mapped_column(String)
    input_snapshot: Mapped[dict] = mapped_column(JSON)
    output: Mapped[dict | None] = mapped_column(JSON)
    raw_output: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="queued")  # queued|running|completed|blocked|failed
    error: Mapped[str | None] = mapped_column(String)
    professional_rating: Mapped[int | None] = mapped_column(SmallInteger)
    professional_decision: Mapped[str | None] = mapped_column(String)  # accepted|edited|discarded
    professional_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = _now()
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))

class Report(Base):
    __tablename__ = "reports"
    id: Mapped[str] = _id()
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    wound_id: Mapped[str] = mapped_column(ForeignKey("wounds.id"))
    generated_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    period_start: Mapped[dt.date | None] = mapped_column(Date)
    period_end: Mapped[dt.date | None] = mapped_column(Date)
    blob_path: Mapped[str] = mapped_column(String)
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[dt.datetime] = _now()
