from supabase import create_client
import os
from datetime import datetime
 
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))
 
QUESTIONNAIRES = {
    "Dermatologie": ["Depuis combien de temps ?", "La lesion s'etend-elle ?", "Y a-t-il des demangeaisons ?", "Avez-vous de la fievre ?", "Avez-vous des allergies connues ?"],
    "Cardiologie": ["Avez-vous des douleurs thoraciques ?", "Avez-vous des palpitations ?", "Etes-vous essoufle au repos ?", "Avez-vous des antecedents cardiaques ?"],
    "Medecine generale": ["Depuis combien de temps ?", "Avez-vous de la fievre ?", "Prenez-vous des medicaments ?", "Avez-vous des allergies ?", "Avez-vous consulte recemment ?"],
    "Gynecologie": ["Quel est votre cycle habituel ?", "Avez-vous des douleurs ?", "Y a-t-il des saignements anormaux ?", "Etes-vous enceinte ou pourriez-vous l'etre ?"],
    "Psychiatrie": ["Depuis combien de temps ressentez-vous cela ?", "Dormez-vous normalement ?", "Avez-vous des pensees envahissantes ?", "Prenez-vous un traitement ?"],
    "default": ["Depuis combien de temps ?", "Intensite de 1 a 10 ?", "Avez-vous de la fievre ?", "Prenez-vous des medicaments ?", "Avez-vous des allergies ?"],
}
 
async def create_case(patient_id: str, specialty: str, chief_complaint: str, symptoms: list, answers: dict) -> dict:
    res = supabase.table("async_cases").insert({
        "patient_id": patient_id,
        "specialty": specialty,
        "chief_complaint": chief_complaint,
        "symptoms": symptoms,
        "questionnaire_answers": answers,
        "triage_level": "async",  # valeur fixe : Medivio n'oriente pas, c'est le médecin qui décide
        "status": "pending",
    }).execute()
 
    return res.data[0]
 
async def get_patient_cases(patient_id: str) -> list:
    res = supabase.table("async_cases")\
        .select("*")\
        .eq("patient_id", patient_id)\
        .order("created_at", desc=True)\
        .execute()
    return res.data
 
async def get_doctor_cases(doctor_id: str) -> list:
    res = supabase.table("async_cases")\
        .select("*")\
        .in_("status", ["pending", "in_review"])\
        .order("created_at", desc=True)\
        .execute()
    return res.data
 
async def get_case(case_id: str) -> dict | None:
    res = supabase.table("async_cases")\
        .select("*")\
        .eq("id", case_id)\
        .execute()
    if not res.data:
        return None
    case = res.data[0]
    messages = supabase.table("async_messages")\
        .select("*")\
        .eq("case_id", case_id)\
        .order("created_at")\
        .execute()
    case["messages"] = messages.data
    return case
 
async def respond_to_case(case_id: str, doctor_id: str, response: str) -> dict:
    supabase.table("async_cases").update({
        "doctor_id": doctor_id,
        "doctor_response": response,
        "status": "answered",
        "answered_at": datetime.now().isoformat(),
    }).eq("id", case_id).execute()
 
    supabase.table("async_messages").insert({
        "case_id": case_id,
        "sender_id": doctor_id,
        "sender_role": "doctor",
        "message": response,
    }).execute()
 
    return {"success": True}
 
async def escalate_case(case_id: str) -> dict:
    res = supabase.table("async_cases")\
        .update({"status": "escalated", "triage_level": "video"})\
        .eq("id", case_id)\
        .execute()
    return res.data[0] if res.data else {}
 
def get_questionnaire(specialty: str) -> list:
    return QUESTIONNAIRES.get(specialty, QUESTIONNAIRES["default"])