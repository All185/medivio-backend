from supabase import create_client
from mistralai import Mistral
import os
import json
 
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))
client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
 
SPECIALTIES = [
    "Cardiologie", "Dermatologie", "Neurologie", "Psychiatrie",
    "Pediatrie", "Gynecologie", "Ophtalmologie", "ORL",
    "Orthopédie", "Gastro-enterologie", "Endocrinologie",
    "Pneumologie", "Rhumatologie", "Urologie", "Medecine generale"
]
 
async def get_all_specialists(specialty: str = None, city: str = None) -> list:
    query = supabase.table("specialist_profiles").select("*")
    if specialty:
        query = query.eq("specialty", specialty)
    if city:
        query = query.ilike("city", f"%{city}%")
    query = query.order("average_rating", desc=True)
    res = query.execute()
    return res.data
 
async def get_specialist(specialist_id: str) -> dict | None:
    res = supabase.table("specialist_profiles")\
        .select("*")\
        .eq("id", specialist_id)\
        .execute()
    if not res.data:
        return None
    specialist = res.data[0]
    reviews = supabase.table("specialist_reviews")\
        .select("*")\
        .eq("specialist_id", specialist_id)\
        .order("created_at", desc=True)\
        .limit(10)\
        .execute()
    specialist["reviews"] = reviews.data
    return specialist
 
async def create_specialist_profile(data: dict) -> dict:
    res = supabase.table("specialist_profiles").insert(data).execute()
    return res.data[0]
 
async def claim_profile(specialist_id: str, user_id: str) -> dict:
    res = supabase.table("specialist_profiles").update({
        "user_id": user_id,
        "is_claimed": True,
    }).eq("id", specialist_id).execute()
    return res.data[0]
 
async def add_review(specialist_id: str, patient_id: str, rating: int, comment: str) -> dict:
    supabase.table("specialist_reviews").insert({
        "specialist_id": specialist_id,
        "patient_id": patient_id,
        "rating": rating,
        "comment": comment,
    }).execute()
 
    reviews = supabase.table("specialist_reviews")\
        .select("rating")\
        .eq("specialist_id", specialist_id)\
        .execute()
 
    avg = sum(r["rating"] for r in reviews.data) / len(reviews.data)
    supabase.table("specialist_profiles").update({
        "average_rating": round(avg, 2),
        "total_reviews": len(reviews.data),
    }).eq("id", specialist_id).execute()
 
    return {"success": True, "new_average": round(avg, 2)}
 
async def match_specialist(symptoms: str) -> dict:
    """Suggère une spécialité à partir de ce que décrit le patient.

    Pas de niveau d'urgence et pas d'évaluation de gravité : le patient reste libre
    de choisir, et le renvoi vers le 15 est un élément fixe de l'écran.
    """
    specialty = "Medecine generale"
    try:
        prompt = f"""Tu aides un patient a choisir quelle specialite medicale consulter.
Le patient ecrit : {symptoms}

Reponds UNIQUEMENT en JSON valide :
{{"specialty": "une des specialites suivantes : {', '.join(SPECIALTIES)}"}}
"""
        response = await client.chat.complete_async(
            model="mistral-small-latest",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=60,
            response_format={"type": "json_object"},
        )
        suggested = json.loads(response.choices[0].message.content).get("specialty")
        # On n'accepte qu'une valeur de la liste : jamais une réponse libre du modèle
        if suggested in SPECIALTIES:
            specialty = suggested
    except Exception:
        pass
    specialists = await get_all_specialists(specialty=specialty)
    return {"specialty": specialty, "specialists": specialists[:5]}
