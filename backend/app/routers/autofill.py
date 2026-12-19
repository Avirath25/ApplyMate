from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user
from app.services.autofill_service import flatten_profile_for_autofill, match_form_fields

router = APIRouter(prefix="/autofill", tags=["Smart Autofill"])


class DetectedField(BaseModel):
    field_id: str
    label: Optional[str] = None
    placeholder: Optional[str] = None
    name: Optional[str] = None
    aria_label: Optional[str] = None
    nearby_text: Optional[str] = None
    input_type: str = "text"
    options: List[str] = Field(default_factory=list)


class AnalyzeFormRequest(BaseModel):
    page_url: Optional[str] = None
    page_title: Optional[str] = None
    fields: List[DetectedField] = Field(default_factory=list)


class AutofillHistoryRequest(BaseModel):
    page_url: str
    page_title: Optional[str] = None
    fields_detected: int = 0
    fields_filled: int = 0
    form_type: str = "standard"


@router.get("/profile-data")
async def get_autofill_profile_data(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    default_resume = await db.resumes.find_one({"user_id": uid, "is_default": True})
    if not default_resume:
        default_resume = await db.resumes.find_one({"user_id": uid})
    academic_records = [r async for r in db.academic_records.find({"user_id": uid})]

    flat = flatten_profile_for_autofill(profile, default_resume, academic_records)
    return {
        "profile_data": flat,
        "has_default_resume": bool(default_resume),
    }


@router.post("/analyze")
@router.post("/match")
async def analyze_and_match_form(
    payload: AnalyzeFormRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    default_resume = await db.resumes.find_one({"user_id": uid, "is_default": True})
    academic_records = [r async for r in db.academic_records.find({"user_id": uid})]
    flat = flatten_profile_for_autofill(profile, default_resume, academic_records)

    field_dicts = [f.model_dump() for f in payload.fields]
    matched = match_form_fields(field_dicts, flat)

    matched_count = sum(1 for m in matched if m["status"] == "matched")
    missing_count = sum(1 for m in matched if m["status"] == "missing_in_profile")

    return {
        "page_url": payload.page_url,
        "total_fields": len(matched),
        "matched_count": matched_count,
        "missing_in_profile_count": missing_count,
        "mappings": matched,
    }


@router.post("/history")
async def record_autofill_history(
    payload: AutofillHistoryRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    doc = {
        "user_id": current_user["id"],
        "page_url": payload.page_url,
        "page_title": payload.page_title,
        "fields_detected": payload.fields_detected,
        "fields_filled": payload.fields_filled,
        "form_type": payload.form_type,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.autofill_history.insert_one(doc)
    return {"id": str(res.inserted_id), "status": "recorded"}


@router.get("/history")
async def list_autofill_history(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    items = []
    async for doc in db.autofill_history.find({"user_id": current_user["id"]}).sort("created_at", -1).limit(30):
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)
    return items
