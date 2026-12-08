from fastapi import APIRouter, HTTPException, status, Depends
from app.config import settings
from app.auth.models import UserOut
from app.auth.dependencies import get_current_user
from app.triage.models import TriageRequest, TriageOut
from supabase import create_client, Client

router = APIRouter(prefix="/triage", tags=["triage"])

supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_SERVICE_ROLE_KEY
)


def build_declaration(body: TriageRequest) -> str:
    """Met en forme ce que le patient a déclaré, sans aucune évaluation."""
    lines = [
        "DEMANDE DU PATIENT (déclarée par le patient, non évaluée par Medivio) :",
        f"Symptômes : {body.symptoms}",
        f"Durée : {body.duration}",
        f"Intensité ressentie (1 à 10) : {body.severity}",
        f"Antécédents déclarés : {body.medical_history or 'Non renseignés'}",
    ]
    return "\n".join(lines)


@router.post("/", response_model=TriageOut, status_code=201)
async def create_triage(
    body: TriageRequest,
    current_user: UserOut = Depends(get_current_user)
):
    """Transmet au médecin la demande décrite par le patient, sans l'évaluer.

    Aucun niveau d'urgence, aucune recommandation, aucun appel à un modèle d'IA.
    """

    # Le rendez-vous doit appartenir au patient connecté.
    # Même réponse si le rendez-vous n'existe pas ou appartient à un autre.
    found = supabase.table("appointments")\
        .select("id, patient_id, notes")\
        .eq("id", body.appointment_id)\
        .execute()

    if not found.data or str(found.data[0]["patient_id"]) != str(current_user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Rendez-vous introuvable")

    declaration = build_declaration(body)
    existing = found.data[0].get("notes")
    notes = f"{existing}\n\n{declaration}" if existing else declaration

    supabase.table("appointments").update({
        "notes": notes
    }).eq("id", body.appointment_id).execute()

    return TriageOut(appointment_id=body.appointment_id)
