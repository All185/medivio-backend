from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from app.auth.dependencies import get_current_user
from app.auth.models import UserRole
from app.chronic.service import (
    add_vital_record,
    get_vital_records,
    get_doctor_patients_vitals,
)

router = APIRouter(prefix="/chronic", tags=["chronic"])

# Les bornes ci-dessous écartent les valeurs impossibles (faute de frappe). Ce ne sont
# pas des seuils cliniques : Medivio ne juge pas si une mesure est normale ou non.
class VitalRecordRequest(BaseModel):
    source: Optional[str] = Field(default="manual", max_length=50)
    blood_pressure_systolic: Optional[int] = Field(default=None, ge=30, le=300)
    blood_pressure_diastolic: Optional[int] = Field(default=None, ge=20, le=200)
    heart_rate: Optional[int] = Field(default=None, ge=20, le=300)
    oxygen_saturation: Optional[float] = Field(default=None, ge=30, le=100)
    blood_glucose: Optional[float] = Field(default=None, ge=0, le=2000)
    weight: Optional[float] = Field(default=None, ge=1, le=500)
    respiratory_rate: Optional[int] = Field(default=None, ge=2, le=100)
    temperature: Optional[float] = Field(default=None, ge=25, le=45)
    notes: Optional[str] = Field(default=None, max_length=1000)

@router.post("/vitals")
async def add_vitals(req: VitalRecordRequest, user=Depends(get_current_user)):
    return await add_vital_record(user.id, req.model_dump(exclude_none=True))

@router.get("/vitals")
async def get_vitals(user=Depends(get_current_user)):
    return await get_vital_records(user.id)

@router.get("/doctor/overview")
async def doctor_overview(user=Depends(get_current_user)):
    if user.role != UserRole.doctor:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Accès réservé aux médecins")
    return await get_doctor_patients_vitals(user.id)
