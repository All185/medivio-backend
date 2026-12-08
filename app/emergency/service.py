import os
from supabase import create_client

supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))


async def notify_doctor(patient_id: str) -> str | None:
    """Prévient un médecin disponible qu'un patient a envoyé une demande urgente.

    Aucune évaluation de gravité : la notification ne porte aucun niveau.
    """
    res = supabase.table("doctors")\
        .select("id")\
        .eq("available", True)\
        .limit(1)\
        .execute()

    if not res.data:
        return None

    doctor_id = res.data[0]["id"]

    supabase.table("notifications").insert({
        "doctor_id": doctor_id,
        "patient_id": patient_id,
        "type": "emergency",
        "read": False,
    }).execute()

    return doctor_id
