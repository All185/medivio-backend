from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from mistralai import Mistral
from app.auth.dependencies import get_current_user
from app.auth.models import UserRole
import os
import json

router = APIRouter(prefix="/summary", tags=["summary"])

client = Mistral(api_key=os.environ.get("MISTRAL_API_KEY"))


class SummaryRequest(BaseModel):
    consultation_notes: str = Field(min_length=1, max_length=10000)
    patient_symptoms: str | None = Field(default=None, max_length=2000)
    consultation_duration: int | None = Field(default=None, ge=1, le=600)


# Brouillon descriptif : il reformule ce que le médecin a écrit. Il ne contient ni
# diagnostic, ni prescription, ni recommandation produits par le modèle.
class SummaryResponse(BaseModel):
    consultation_reason: str
    elements_noted: str
    follow_up_noted: str
    full_summary: str


@router.post("/generate", response_model=SummaryResponse)
async def generate_summary(request: SummaryRequest, user=Depends(get_current_user)):
    if user.role != UserRole.doctor:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Accès réservé aux médecins")
    try:
        prompt = f"""Tu mets en forme les notes d'un medecin. Tu reformules uniquement ce qui est ecrit dans les notes ci-dessous.
Tu n'ajoutes aucun diagnostic, aucune prescription, aucune recommandation et aucune information absente des notes.
Si une rubrique n'est pas abordee dans les notes, mets une chaine vide.

Notes du medecin : {request.consultation_notes}
Symptomes declares par le patient : {request.patient_symptoms or "Non renseignes"}
Duree de la consultation : {request.consultation_duration or "Non renseignee"} minutes

Reponds UNIQUEMENT en JSON valide avec exactement ces champs :
- consultation_reason : motif de la consultation, tel qu'il ressort des notes
- elements_noted : elements releves par le medecin, tels qu'ecrits dans les notes
- follow_up_noted : suite ou suivi, uniquement s'ils sont mentionnes dans les notes
- full_summary : compte-rendu en un paragraphe, fidele aux notes"""

        response = await client.chat.complete_async(
            model="mistral-small-latest",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=1000,
        )

        data = json.loads(response.choices[0].message.content)
        return SummaryResponse(**{k: str(data.get(k) or "") for k in SummaryResponse.model_fields})

    except Exception:
        # Pas de détail technique renvoyé au client
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="Génération du résumé indisponible")
