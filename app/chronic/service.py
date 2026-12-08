from supabase import create_client
import os

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

# Medivio enregistre et transmet les mesures. Aucun seuil, aucune alerte, aucune
# interprétation : c'est le médecin qui lit les valeurs et décide.

async def add_vital_record(patient_id: str, data: dict) -> dict:
    data["patient_id"] = patient_id
    data["source"] = data.get("source", "manual")
    res = supabase.table("vital_records").insert(data).execute()
    return {"record": res.data[0], "alerts": []}  # "alerts" conservé vide le temps de la transition

async def get_vital_records(patient_id: str, limit: int = 30) -> list:
    res = supabase.table("vital_records")\
        .select("*")\
        .eq("patient_id", patient_id)\
        .order("recorded_at", desc=True)\
        .limit(limit)\
        .execute()
    return res.data

async def get_doctor_patients_vitals(doctor_id: str) -> list:
    appointments = supabase.table("appointments")\
        .select("patient_id")\
        .eq("doctor_id", doctor_id)\
        .execute()

    patient_ids = list(set([a["patient_id"] for a in appointments.data]))
    if not patient_ids:
        return []

    results = []
    for patient_id in patient_ids:
        latest = supabase.table("vital_records")\
            .select("*")\
            .eq("patient_id", patient_id)\
            .order("recorded_at", desc=True)\
            .limit(1)\
            .execute()

        results.append({
            "patient_id": patient_id,
            "latest_record": latest.data[0] if latest.data else None,
        })

    return results
