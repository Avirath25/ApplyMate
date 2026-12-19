from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user

router = APIRouter(prefix="/applications", tags=["Application Tracker"])

ApplicationStatus = Literal[
    "Saved",
    "Interested",
    "Ready to Apply",
    "Applying",
    "Applied",
    "Assessment Pending",
    "Assessment Scheduled",
    "Interview Scheduled",
    "Selected",
    "Rejected",
    "Withdrawn",
]


class ApplicationCreate(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=150)
    job_title: str = Field(..., min_length=1, max_length=150)
    job_location: Optional[str] = None
    application_url: Optional[str] = None
    application_date: Optional[str] = None
    deadline: Optional[str] = None
    resume_used: Optional[str] = None
    status: ApplicationStatus = "Saved"
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    follow_up_date: Optional[str] = None


class ApplicationUpdate(BaseModel):
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    job_location: Optional[str] = None
    application_url: Optional[str] = None
    application_date: Optional[str] = None
    deadline: Optional[str] = None
    resume_used: Optional[str] = None
    status: Optional[ApplicationStatus] = None
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    follow_up_date: Optional[str] = None


def _serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


async def _create_notification(uid: str, title: str, message: str, notif_type: str = "application") -> None:
    db = get_database()
    await db.notifications.insert_one(
        {
            "user_id": uid,
            "title": title,
            "message": message,
            "type": notif_type,
            "is_read": False,
            "created_at": datetime.now(timezone.utc),
        }
    )


@router.get("/stats")
async def get_application_stats(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    total_opportunities = await db.opportunities.count_documents({"user_id": uid})
    apps = [a async for a in db.applications.find({"user_id": uid})]

    total_applications = len(apps)
    pending_statuses = {"Saved", "Interested", "Ready to Apply", "Applied", "Assessment Pending"}
    pending_count = sum(1 for a in apps if a.get("status") in pending_statuses)
    interviews_count = sum(1 for a in apps if a.get("status") == "Interview Scheduled")
    selected_count = sum(1 for a in apps if a.get("status") == "Selected")
    rejected_count = sum(1 for a in apps if a.get("status") == "Rejected")

    upcoming_deadlines = [
        {
            "id": str(a["_id"]),
            "company_name": a.get("company_name"),
            "job_title": a.get("job_title"),
            "deadline": a.get("deadline"),
            "status": a.get("status"),
        }
        for a in apps
        if a.get("deadline") and a.get("status") not in {"Rejected", "Withdrawn", "Selected"}
    ][:5]

    return {
        "total_opportunities": total_opportunities,
        "total_applications": total_applications,
        "pending_applications": pending_count,
        "interviews_scheduled": interviews_count,
        "selected_applications": selected_count,
        "rejected_applications": rejected_count,
        "upcoming_deadlines": upcoming_deadlines,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_application(payload: ApplicationCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "user_id": uid, "created_at": now, "updated_at": now}
    res = await db.applications.insert_one(doc)
    doc["_id"] = res.inserted_id
    await _create_notification(
        uid,
        f"Application Added: {payload.company_name}",
        f"{payload.job_title} tracked with status '{payload.status}'.",
    )
    return _serialize(doc)


@router.get("")
async def list_applications(
    status_filter: Optional[str] = Query(None, alias="status"),
    company: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    query: Dict[str, Any] = {"user_id": current_user["id"]}
    if status_filter:
        query["status"] = status_filter
    if company:
        query["company_name"] = {"$regex": company, "$options": "i"}
    if search:
        query["$or"] = [
            {"company_name": {"$regex": search, "$options": "i"}},
            {"job_title": {"$regex": search, "$options": "i"}},
            {"notes": {"$regex": search, "$options": "i"}},
        ]

    sort_field = sort_by if sort_by in {"deadline", "application_date", "created_at"} else "created_at"
    sort_dir = 1 if sort_field == "deadline" else -1
    return [_serialize(d) async for d in db.applications.find(query).sort(sort_field, sort_dir)]


@router.get("/{app_id}")
async def get_application(app_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(app_id):
        raise HTTPException(status_code=400, detail="Invalid application ID")
    db = get_database()
    doc = await db.applications.find_one({"_id": ObjectId(app_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Application not found")
    return _serialize(doc)


@router.put("/{app_id}")
@router.patch("/{app_id}")
async def update_application(
    app_id: str,
    payload: ApplicationUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if not ObjectId.is_valid(app_id):
        raise HTTPException(status_code=400, detail="Invalid application ID")
    db = get_database()
    uid = current_user["id"]
    existing = await db.applications.find_one({"_id": ObjectId(app_id), "user_id": uid})
    if not existing:
        raise HTTPException(status_code=404, detail="Application not found")

    updates = payload.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc)

    updated = await db.applications.find_one_and_update(
        {"_id": ObjectId(app_id), "user_id": uid},
        {"$set": updates},
        return_document=True,
    )
    if payload.status and payload.status != existing.get("status"):
        await _create_notification(
            uid,
            f"Status Updated: {updated.get('company_name')}",
            f"Application moved to '{payload.status}'.",
        )
    return _serialize(updated)


@router.delete("/{app_id}")
async def delete_application(app_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(app_id):
        raise HTTPException(status_code=400, detail="Invalid application ID")
    db = get_database()
    res = await db.applications.delete_one({"_id": ObjectId(app_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"message": "Application deleted"}
