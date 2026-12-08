from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.auth.dependencies import get_current_user
from app.auth.models import UserRole
from app.emergency.service import find_available_doctor
from supabase import create_client
import os

router = APIRouter(prefix="/emergency", tags=["emergency"])

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))


class EmergencyRequest(BaseModel):
    symptoms: str = Field(min_length=1, max_length=2000)
    pain_level: int = Field(ge=1, le=10)  # douleur ressentie, déclarée par le patient


class EmergencyResponse(BaseModel):
    status: str = "transmitted"
    available_doctor_id: str | None = None


def require_doctor(user) -> None:
    if user.role != UserRole.doctor:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Accès réservé aux médecins")


@router.post("/request", response_model=EmergencyResponse)
@router.post("/analyze", response_model=EmergencyResponse)  # ancien nom, conservé pour la transition
async def send_request(req: EmergencyRequest, user=Depends(get_current_user)):
    """Transmet à un médecin la demande décrite par le patient.

    Aucune évaluation de gravité, aucun appel à un modèle d'IA. L'identifiant du
    patient vient de la session, jamais du corps de la requête.
    """
    patient_id = str(user.id)

    supabase.table("emergencies").insert({
        "patient_id": patient_id,
        "symptoms": req.symptoms,
        "pain_level": req.pain_level,
    }).execute()

    doctor_id = await find_available_doctor()

    return EmergencyResponse(available_doctor_id=doctor_id)


@router.get("/active")
async def get_active_emergencies(user=Depends(get_current_user)):
    require_doctor(user)
    res = supabase.table("emergencies")\
        .select("*, patients(full_name)")\
        .eq("handled", False)\
        .order("created_at", desc=True)\
        .execute()
    return res.data


@router.patch("/{emergency_id}/handled")
async def mark_handled(emergency_id: str, user=Depends(get_current_user)):
    require_doctor(user)
    supabase.table("emergencies").update({"handled": True}).eq("id", emergency_id).execute()
    return {"success": True}
