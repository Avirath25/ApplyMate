import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.database import get_database
from app.core.security import get_current_user
from app.services.placement_capture import process_and_store_capture
from app.services.placement_eligibility import evaluate_placement_eligibility
from app.services.placement_parser import is_safe_public_url, parse_placement_message
from app.services.resume_service import extract_text_from_bytes

router = APIRouter(prefix="/placement-inbox", tags=["Smart Placement Inbox"])
limiter = Limiter(key_func=get_remote_address)

ALLOWED_CAPTURE_EXTS = {".pdf", ".txt", ".png", ".jpg", ".jpeg", ".webp"}


def _validate_file_magic(content: bytes, ext: str) -> bool:
    """Validate actual file magic bytes rather than trusting only extension/MIME type."""
    if ext == ".pdf":
        return content.startswith(b"%PDF-")
    if ext == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {".jpg", ".jpeg"}:
        return content.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == ".txt":
        return b"\x00" not in content[:1024]
    return False


class CaptureMessageRequest(BaseModel):
    message_text: str = Field(..., min_length=3, max_length=15000)
    source: Literal[
        "android_share",
        "manual_submission",
        "direct_link",
        "whatsapp_forward",
        "whatsapp_web_capture",
    ] = "manual_submission"


class InboxPatchRequest(BaseModel):
    status: Optional[Literal["New", "Saved", "Applied", "Ignored"]] = None


class InboxEditRequest(BaseModel):
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    deadline: Optional[str] = None
    application_url: Optional[str] = None
    minimum_cgpa: Optional[float] = None
    active_backlogs_allowed: Optional[int] = None
    eligible_branches: Optional[List[str]] = None
    graduation_years: Optional[List[int]] = None


class MarkAppliedRequest(BaseModel):
    notes: Optional[str] = None
    resume_used: Optional[str] = None


def _serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


@router.post("/capture", status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def capture_placement_message(
    request: Request,
    payload: CaptureMessageRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await process_and_store_capture(
        user_id=current_user["id"],
        message_text=payload.message_text,
        source=payload.source,
    )


@router.post("/capture-file", status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def capture_placement_file(
    request: Request,
    file: UploadFile = File(...),
    notes_text: str = Form(""),
    source: str = Form("manual_submission"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await _handle_multiple_capture_files([file], notes_text, source, current_user)


@router.post("/capture-files", status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def capture_multiple_placement_files(
    request: Request,
    files: List[UploadFile] = File(...),
    notes_text: str = Form(""),
    source: str = Form("android_share"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await _handle_multiple_capture_files(files, notes_text, source, current_user)


async def _handle_multiple_capture_files(
    files: List[UploadFile],
    notes_text: str,
    source: str,
    current_user: Dict[str, Any],
) -> Dict[str, Any]:
    settings = get_settings()
    uid = current_user["id"]
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    dest_dir = settings.upload_path / uid / "captures"
    dest_dir.mkdir(parents=True, exist_ok=True)

    extracted_parts: List[str] = []
    if notes_text.strip():
        extracted_parts.append(notes_text.strip())
    attachments_meta: List[Dict[str, Any]] = []

    for f in files[:10]:
        filename = f.filename or "placement_file"
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_CAPTURE_EXTS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Allowed: PDF, TXT, PNG, JPG, WEBP.",
            )
        content = await f.read()
        if len(content) > max_bytes:
            raise HTTPException(status_code=413, detail=f"File '{filename}' exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
        if not _validate_file_magic(content, ext):
            raise HTTPException(status_code=400, detail=f"File '{filename}' content does not match its declared type.")

        stored_name = f"{uuid.uuid4().hex}{ext}"
        (dest_dir / stored_name).write_bytes(content)
        attachments_meta.append({"filename": filename, "stored_filename": stored_name, "content_type": f.content_type})

        txt = extract_text_from_bytes(content, filename)
        if txt:
            extracted_parts.append(txt)

    combined_text = "\n".join(extracted_parts).strip()
    if not combined_text:
        return {
            "duplicate_message": False,
            "is_placement": False,
            "opportunities_created": 0,
            "opportunities": [],
            "attachment_saved": ", ".join(a["filename"] for a in attachments_meta),
            "message": "Attachment(s) saved. No readable text was detected—add a short description or URL to analyze.",
        }

    valid_sources = {"android_share", "manual_submission", "direct_link", "whatsapp_forward", "whatsapp_web_capture"}
    safe_source = source if source in valid_sources else "manual_submission"
    result = await process_and_store_capture(
        user_id=uid,
        message_text=combined_text,
        source=safe_source,
        attachments=attachments_meta,
    )
    result["attachment_saved"] = ", ".join(a["filename"] for a in attachments_meta)
    return result


@router.post("/analyze")
async def analyze_only(payload: CaptureMessageRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    parsed = await parse_placement_message(payload.message_text)
    profile = await db.student_profiles.find_one({"user_id": current_user["id"]}) or {}
    if parsed["is_placement"]:
        for opp in parsed["opportunities"]:
            opp["eligibility_result"] = evaluate_placement_eligibility(opp, profile)
    return parsed


@router.get("")
async def list_inbox_opportunities(
    eligibility: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    query: Dict[str, Any] = {"user_id": current_user["id"]}
    if eligibility:
        query["eligibility_result.status"] = eligibility
    if status_filter:
        query["status"] = status_filter
    else:
        query["status"] = {"$ne": "Ignored"}
    if source:
        query["source"] = source
    if search:
        query["$or"] = [
            {"company_name": {"$regex": search, "$options": "i"}},
            {"job_title": {"$regex": search, "$options": "i"}},
            {"job_description": {"$regex": search, "$options": "i"}},
        ]

    items = [_serialize(doc) async for doc in db.placement_inbox.find(query).sort("created_at", -1)]
    return items


@router.get("/captured-messages/list")
async def list_captured_messages(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [
        _serialize(doc)
        async for doc in db.captured_messages.find({"user_id": current_user["id"]}).sort("created_at", -1).limit(50)
    ]


@router.delete("/captured-messages/{msg_id}")
async def delete_captured_message(msg_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(msg_id):
        raise HTTPException(status_code=400, detail="Invalid message ID")
    db = get_database()
    res = await db.captured_messages.delete_one({"_id": ObjectId(msg_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Captured message not found")
    return {"message": "Captured message deleted"}


@router.get("/{opp_id}")
async def get_inbox_opportunity(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    doc = await db.placement_inbox.find_one({"_id": ObjectId(opp_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return _serialize(doc)


@router.patch("/{opp_id}")
async def update_inbox_opportunity(
    opp_id: str,
    payload: InboxPatchRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    updates = payload.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc)
    doc = await db.placement_inbox.find_one_and_update(
        {"_id": ObjectId(opp_id), "user_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return _serialize(doc)


@router.patch("/{opp_id}/edit")
async def edit_inbox_opportunity_details(
    opp_id: str,
    payload: InboxEditRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Allow student to correct extracted opportunity details and recalculate eligibility."""
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    uid = current_user["id"]
    existing = await db.placement_inbox.find_one({"_id": ObjectId(opp_id), "user_id": uid})
    if not existing:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    if payload.application_url and not is_safe_public_url(payload.application_url):
        raise HTTPException(status_code=400, detail="Invalid or unsafe application URL.")

    updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
    for k in ["company_name", "job_title", "location", "salary", "deadline", "application_url"]:
        val = getattr(payload, k)
        if val is not None:
            updates[k] = val

    reqs = dict(existing.get("eligibility_requirements") or {})
    for k in ["minimum_cgpa", "active_backlogs_allowed", "eligible_branches", "graduation_years"]:
        val = getattr(payload, k)
        if val is not None:
            reqs[k] = val
    updates["eligibility_requirements"] = reqs

    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    updates["eligibility_result"] = evaluate_placement_eligibility(reqs, profile)

    updated = await db.placement_inbox.find_one_and_update(
        {"_id": ObjectId(opp_id), "user_id": uid},
        {"$set": updates},
        return_document=True,
    )
    return _serialize(updated)


@router.delete("/{opp_id}")
async def delete_inbox_opportunity(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    res = await db.placement_inbox.delete_one({"_id": ObjectId(opp_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return {"message": "Opportunity deleted from inbox"}


@router.post("/{opp_id}/eligibility")
async def recheck_inbox_eligibility(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    uid = current_user["id"]
    doc = await db.placement_inbox.find_one({"_id": ObjectId(opp_id), "user_id": uid})
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    reqs = doc.get("eligibility_requirements") or {}
    eligibility = evaluate_placement_eligibility(reqs, profile)

    await db.placement_inbox.update_one(
        {"_id": ObjectId(opp_id)},
        {"$set": {"eligibility_result": eligibility, "updated_at": datetime.now(timezone.utc)}},
    )
    return eligibility


@router.post("/{opp_id}/mark-applied")
async def mark_inbox_applied(
    opp_id: str,
    payload: MarkAppliedRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Explicit student confirmation that they submitted the application; saves to Application Tracker."""
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    uid = current_user["id"]
    doc = await db.placement_inbox.find_one({"_id": ObjectId(opp_id), "user_id": uid})
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    now = datetime.now(timezone.utc)
    await db.placement_inbox.update_one(
        {"_id": ObjectId(opp_id)},
        {"$set": {"status": "Applied", "updated_at": now}},
    )

    app_doc = {
        "user_id": uid,
        "company_name": doc.get("company_name"),
        "job_title": doc.get("job_title"),
        "job_location": doc.get("location"),
        "application_url": doc.get("application_url"),
        "application_date": now.strftime("%Y-%m-%d"),
        "deadline": doc.get("deadline"),
        "resume_used": payload.resume_used,
        "status": "Applied",
        "notes": payload.notes or f"Applied from Smart Placement Inbox ({doc.get('source')})",
        "inbox_opportunity_id": opp_id,
        "created_at": now,
        "updated_at": now,
    }
    app_res = await db.applications.insert_one(app_doc)
    return {
        "message": "Marked as Applied and added to Application Tracker.",
        "application_id": str(app_res.inserted_id),
    }
