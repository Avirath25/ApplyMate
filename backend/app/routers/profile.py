from datetime import datetime, timezone
from typing import Any, Dict, List

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_database
from app.core.security import get_current_user, log_audit_event
from app.schemas.profile import (
    AcademicRecordCreate,
    CertificationCreate,
    ProfileCompletionResponse,
    ProfileUpdateRequest,
    ProjectCreate,
)
from app.services.profile_service import calculate_profile_completion, deep_merge

router = APIRouter(prefix="/profile", tags=["Student Profile"])


def _serialize_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


async def _get_or_create_profile(user: Dict[str, Any]) -> Dict[str, Any]:
    db = get_database()
    uid = user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid})
    if not profile:
        now = datetime.now(timezone.utc)
        profile = {
            "user_id": uid,
            "personal": {
                "full_name": user.get("full_name", ""),
                "email": user.get("email", ""),
                "primary_mobile": user.get("mobile_number", ""),
            },
            "academic": {"college_name": user.get("college_name", "")},
            "previous_education": {},
            "professional": {
                "technical_skills": [],
                "programming_languages": [],
                "frameworks": [],
                "databases": [],
                "tools": [],
                "soft_skills": [],
                "achievements": [],
                "publications": [],
                "internships": [],
                "work_experience": [],
            },
            "online_profiles": {},
            "preferences": {
                "preferred_locations": [],
                "preferred_roles": [],
                "willing_to_relocate": True,
            },
            "created_at": now,
            "updated_at": now,
        }
        res = await db.student_profiles.insert_one(profile)
        profile["_id"] = res.inserted_id
    return profile


@router.get("")
async def get_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await _get_or_create_profile(current_user)
    academics = [_serialize_doc(x) async for x in db.academic_records.find({"user_id": uid})]
    projects = [_serialize_doc(x) async for x in db.projects.find({"user_id": uid})]
    certifications = [_serialize_doc(x) async for x in db.certifications.find({"user_id": uid})]
    resumes_count = await db.resumes.count_documents({"user_id": uid})

    completion = calculate_profile_completion(profile, projects_count=len(projects), resumes_count=resumes_count)
    serialized = _serialize_doc(profile)
    serialized["academics_list"] = academics
    serialized["projects"] = projects
    serialized["certifications"] = certifications
    serialized["completion"] = completion
    return serialized


@router.put("")
async def replace_profile(payload: ProfileUpdateRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return await _update_profile(payload, current_user, merge=False)


@router.patch("")
async def patch_profile(payload: ProfileUpdateRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return await _update_profile(payload, current_user, merge=True)


async def _update_profile(payload: ProfileUpdateRequest, current_user: Dict[str, Any], merge: bool):
    db = get_database()
    uid = current_user["id"]
    existing = await _get_or_create_profile(current_user)
    update_dict = payload.model_dump(exclude_none=True)

    now = datetime.now(timezone.utc)
    if merge:
        merged = deep_merge(existing, update_dict)
    else:
        merged = dict(existing)
        for section in ["personal", "academic", "previous_education", "professional", "online_profiles", "preferences"]:
            if section in update_dict:
                merged[section] = update_dict[section]

    merged["updated_at"] = now
    await db.student_profiles.update_one(
        {"user_id": uid},
        {
            "$set": {
                "personal": merged.get("personal", {}),
                "academic": merged.get("academic", {}),
                "previous_education": merged.get("previous_education", {}),
                "professional": merged.get("professional", {}),
                "online_profiles": merged.get("online_profiles", {}),
                "preferences": merged.get("preferences", {}),
                "updated_at": now,
            }
        },
    )
    await log_audit_event(uid, "profile.update", {"sections": list(update_dict.keys())})
    return await get_profile(current_user)


@router.delete("")
async def reset_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    now = datetime.now(timezone.utc)
    await db.student_profiles.update_one(
        {"user_id": uid},
        {
            "$set": {
                "personal": {"full_name": current_user.get("full_name", ""), "email": current_user.get("email", "")},
                "academic": {},
                "previous_education": {},
                "professional": {
                    "technical_skills": [],
                    "programming_languages": [],
                    "frameworks": [],
                    "databases": [],
                    "tools": [],
                    "soft_skills": [],
                    "achievements": [],
                    "publications": [],
                    "internships": [],
                    "work_experience": [],
                },
                "online_profiles": {},
                "preferences": {"preferred_locations": [], "preferred_roles": [], "willing_to_relocate": True},
                "updated_at": now,
            }
        },
    )
    await log_audit_event(uid, "profile.reset")
    return {"message": "Profile details cleared."}


@router.get("/completion", response_model=ProfileCompletionResponse)
async def get_profile_completion(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await _get_or_create_profile(current_user)
    projects_count = await db.projects.count_documents({"user_id": uid})
    resumes_count = await db.resumes.count_documents({"user_id": uid})
    return calculate_profile_completion(profile, projects_count=projects_count, resumes_count=resumes_count)


# --- Academic Records Sub-Collection ---
@router.get("/academics")
async def list_academics(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [_serialize_doc(x) async for x in db.academic_records.find({"user_id": current_user["id"]})]


@router.post("/academics", status_code=status.HTTP_201_CREATED)
async def create_academic(payload: AcademicRecordCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "user_id": current_user["id"], "created_at": now, "updated_at": now}
    res = await db.academic_records.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_doc(doc)


@router.put("/academics/{record_id}")
async def update_academic(record_id: str, payload: AcademicRecordCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(record_id):
        raise HTTPException(status_code=400, detail="Invalid academic record ID")
    db = get_database()
    now = datetime.now(timezone.utc)
    res = await db.academic_records.find_one_and_update(
        {"_id": ObjectId(record_id), "user_id": current_user["id"]},
        {"$set": {**payload.model_dump(), "updated_at": now}},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Academic record not found")
    return _serialize_doc(res)


@router.delete("/academics/{record_id}")
async def delete_academic(record_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(record_id):
        raise HTTPException(status_code=400, detail="Invalid academic record ID")
    db = get_database()
    res = await db.academic_records.delete_one({"_id": ObjectId(record_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Academic record not found")
    return {"message": "Academic record deleted"}


# --- Projects Sub-Collection ---
@router.get("/projects")
async def list_projects(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [_serialize_doc(x) async for x in db.projects.find({"user_id": current_user["id"]})]


@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(payload: ProjectCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "user_id": current_user["id"], "created_at": now, "updated_at": now}
    res = await db.projects.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_doc(doc)


@router.put("/projects/{project_id}")
async def update_project(project_id: str, payload: ProjectCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")
    db = get_database()
    res = await db.projects.find_one_and_update(
        {"_id": ObjectId(project_id), "user_id": current_user["id"]},
        {"$set": {**payload.model_dump(), "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Project not found")
    return _serialize_doc(res)


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")
    db = get_database()
    res = await db.projects.delete_one({"_id": ObjectId(project_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project deleted"}


# --- Certifications Sub-Collection ---
@router.get("/certifications")
async def list_certifications(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [_serialize_doc(x) async for x in db.certifications.find({"user_id": current_user["id"]})]


@router.post("/certifications", status_code=status.HTTP_201_CREATED)
async def create_certification(payload: CertificationCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    now = datetime.now(timezone.utc)
    doc = {**payload.model_dump(), "user_id": current_user["id"], "created_at": now, "updated_at": now}
    res = await db.certifications.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_doc(doc)


@router.put("/certifications/{cert_id}")
async def update_certification(cert_id: str, payload: CertificationCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(cert_id):
        raise HTTPException(status_code=400, detail="Invalid certification ID")
    db = get_database()
    res = await db.certifications.find_one_and_update(
        {"_id": ObjectId(cert_id), "user_id": current_user["id"]},
        {"$set": {**payload.model_dump(), "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Certification not found")
    return _serialize_doc(res)


@router.delete("/certifications/{cert_id}")
async def delete_certification(cert_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(cert_id):
        raise HTTPException(status_code=400, detail="Invalid certification ID")
    db = get_database()
    res = await db.certifications.delete_one({"_id": ObjectId(cert_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Certification not found")
    return {"message": "Certification deleted"}
