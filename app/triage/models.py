from pydantic import BaseModel, Field
from typing import Optional


# ── Requêtes entrantes ────────────────────────────

class TriageRequest(BaseModel):
    appointment_id:  str = Field(min_length=1, max_length=64)
    symptoms:        str = Field(min_length=1, max_length=2000)
    duration:        str = Field(min_length=1, max_length=100)    # ex: "3 jours"
    severity:        int = Field(ge=1, le=10)                     # intensité ressentie, 1 à 10
    medical_history: Optional[str] = Field(default=None, max_length=1000)


# ── Réponses sortantes ────────────────────────────

class TriageOut(BaseModel):
    appointment_id: str
    status:         str = "transmitted"
