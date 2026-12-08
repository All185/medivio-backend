import logging
import os
from supabase import create_client

logger = logging.getLogger(__name__)

supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))


async def find_available_doctor() -> str | None:
    """Renvoie l'identifiant d'un médecin disponible, ou None.

    Aucune évaluation de gravité. Les médecins voient la demande dans la liste
    GET /emergency/active (interrogée par leur bandeau d'alerte) : il n'y a pas de
    table de notifications à alimenter. En cas d'erreur de lecture, on répond
    « aucun médecin disponible », ce qui renvoie le patient vers le 15.
    """
    try:
        res = supabase.table("doctors")\
            .select("id")\
            .eq("available", True)\
            .limit(1)\
            .execute()
    except Exception:
        logger.exception("Lecture des médecins disponibles impossible")
        return None
    return res.data[0]["id"] if res.data else None
