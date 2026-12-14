import datetime as dt
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class PatientIn(BaseModel):
    full_name: str
    birth_date: dt.date
    sex: Literal["female", "male", "other", "unknown"]
    main_diagnosis: str | None = None
    comorbidities: list[str] = []
    allergies: list[str] = []
    relevant_history: str | None = None
    photo_consent_at: dt.datetime | None = None
    admission_date: dt.date | None = None

class PatientPatch(BaseModel):
    full_name: str | None = None
    main_diagnosis: str | None = None
    comorbidities: list[str] | None = None
    allergies: list[str] | None = None
    relevant_history: str | None = None
    photo_consent_at: dt.datetime | None = None

class PatientOut(ORM, PatientIn):
    id: str
    active_wounds: int = 0

class WoundIn(BaseModel):
    location: str
    location_detail: str | None = None
    wound_type: Literal["upp", "uv", "uap", "diabetic_foot", "surgical", "traumatic", "other"]
    classification: str | None = None
    onset_date: dt.date | None = None

class WoundOut(ORM, WoundIn):
    id: str
    patient_id: str
    status: str

class AssessmentIn(BaseModel):
    length_cm: float | None = Field(None, ge=0)
    width_cm: float | None = Field(None, ge=0)
    depth_cm: float | None = Field(None, ge=0)
    exudate: Literal["none", "scant", "moderate", "abundant"] | None = None
    tissue_granulation_pct: int | None = Field(None, ge=0, le=100)
    tissue_epithelial_pct: int | None = Field(None, ge=0, le=100)
    tissue_slough_pct: int | None = Field(None, ge=0, le=100)
    tissue_necrosis_pct: int | None = Field(None, ge=0, le=100)
    pain_score: int | None = Field(None, ge=0, le=10)
    infection_signs: bool | None = None
    dressing_used: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def tissues_sum(self):
        t = [self.tissue_granulation_pct, self.tissue_epithelial_pct, self.tissue_slough_pct, self.tissue_necrosis_pct]
        if any(v is not None for v in t) and sum(v or 0 for v in t) != 100:
            raise ValueError("Los porcentajes de tejido deben sumar 100")
        return self

class AssessmentOut(ORM, AssessmentIn):
    id: str
    wound_id: str
    assessed_at: dt.datetime
    area_cm2: float | None = None
    needs_review: bool = False

class PhotoOut(ORM):
    id: str
    wound_id: str
    assessment_id: str | None = None
    taken_at: dt.datetime
    width_px: int | None = None
    height_px: int | None = None
    size_bytes: int | None = None
    has_scale_marker: bool = False

class AnalysisOut(ORM):
    id: str
    photo_id: str
    status: str
    provider: str
    model_version: str
    prompt_version: str
    input_snapshot: dict
    output: dict | None = None
    error: str | None = None
    professional_rating: int | None = None
    professional_decision: str | None = None
    professional_notes: str | None = None
    created_at: dt.datetime

class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    decision: Literal["accepted", "edited", "discarded"]
    notes: str | None = None

class ReportIn(BaseModel):
    wound_id: str
    period_start: dt.date | None = None
    period_end: dt.date | None = None
    include_ai: bool = True

class ReportOut(ORM):
    id: str
    patient_id: str
    wound_id: str
    period_start: dt.date | None = None
    period_end: dt.date | None = None
    version: int
    created_at: dt.datetime
