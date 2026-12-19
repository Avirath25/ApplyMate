import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.database import get_database
from app.core.security import get_current_user, log_audit_event
from app.services.resume_service import extract_text_from_bytes, parse_resume_text

router = APIRouter(tags=["Resumes & Documents"])

ALLOWED_RESUME_EXTS = {".pdf", ".doc", ".docx"}
ALLOWED_DOC_EXTS = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg", ".txt"}


class ResumePatchRequest(BaseModel):
    label: Optional[str] = None
    is_default: Optional[bool] = None


def _serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    out.pop("storage_path", None)
    return out


@router.post("/resumes/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    label: str = Form("General Resume"),
    is_default: bool = Form(False),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    settings = get_settings()
    db = get_database()
    uid = current_user["id"]

    filename = file.filename or "resume.pdf"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_RESUME_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported resume format '{ext}'. Allowed: PDF, DOC, DOCX.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    user_dir = settings.upload_path / uid / "resumes"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = user_dir / stored_name
    dest.write_bytes(content)

    existing_count = await db.resumes.count_documents({"user_id": uid})
    if existing_count == 0:
        is_default = True
    if is_default:
        await db.resumes.update_many({"user_id": uid}, {"$set": {"is_default": False}})

    extracted_text = extract_text_from_bytes(content, filename)
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": uid,
        "original_filename": filename,
        "stored_filename": stored_name,
        "storage_path": str(dest),
        "content_type": file.content_type or "application/octet-stream",
        "size_bytes": len(content),
        "label": label.strip() or "General Resume",
        "is_default": is_default,
        "has_extracted_text": bool(extracted_text),
        "extracted_text": extracted_text[:15000],
        "created_at": now,
        "updated_at": now,
    }
    res = await db.resumes.insert_one(doc)
    doc["_id"] = res.inserted_id
    await log_audit_event(uid, "resume.upload", {"filename": filename, "label": doc["label"]})
    out = _serialize(doc)
    out.pop("extracted_text", None)
    return out


@router.get("/resumes")
async def list_resumes(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    items = []
    async for doc in db.resumes.find({"user_id": current_user["id"]}).sort("created_at", -1):
        d = _serialize(doc)
        d.pop("extracted_text", None)
        items.append(d)
    return items


@router.get("/resumes/{resume_id}")
async def get_resume(resume_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_database()
    doc = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found")
    d = _serialize(doc)
    d.pop("extracted_text", None)
    return d


@router.get("/resumes/{resume_id}/download")
async def download_resume(resume_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_database()
    doc = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found")
    path = Path(doc["storage_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Resume file missing on server")
    return FileResponse(
        path=str(path),
        filename=doc["original_filename"],
        media_type=doc.get("content_type", "application/pdf"),
    )


@router.patch("/resumes/{resume_id}")
async def update_resume(
    resume_id: str,
    payload: ResumePatchRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_database()
    uid = current_user["id"]
    doc = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": uid})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found")

    updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
    if payload.label is not None:
        updates["label"] = payload.label.strip()
    if payload.is_default is True:
        await db.resumes.update_many({"user_id": uid}, {"$set": {"is_default": False}})
        updates["is_default"] = True
    elif payload.is_default is False:
        updates["is_default"] = False

    updated = await db.resumes.find_one_and_update(
        {"_id": ObjectId(resume_id), "user_id": uid},
        {"$set": updates},
        return_document=True,
    )
    d = _serialize(updated)
    d.pop("extracted_text", None)
    return d


@router.post("/resumes/{resume_id}/extract")
async def extract_resume(resume_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Extract resume details for student review before saving to profile."""
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_database()
    doc = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found")

    text = doc.get("extracted_text", "")
    parsed = parse_resume_text(text)
    return {
        "resume_id": resume_id,
        "requires_confirmation": True,
        "extracted": parsed,
    }


@router.delete("/resumes/{resume_id}")
async def delete_resume(resume_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_database()
    doc = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found")
    path = Path(doc.get("storage_path", ""))
    if path.exists():
        path.unlink(missing_ok=True)
    await db.resumes.delete_one({"_id": ObjectId(resume_id), "user_id": current_user["id"]})
    await log_audit_event(current_user["id"], "resume.delete", {"resume_id": resume_id})
    return {"message": "Resume deleted successfully."}


# --- Supporting Documents ---
@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("Other"),
    title: str = Form(""),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    settings = get_settings()
    db = get_database()
    uid = current_user["id"]

    filename = file.filename or "document"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_DOC_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported document format '{ext}'.")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    user_dir = settings.upload_path / uid / "documents"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = user_dir / stored_name
    dest.write_bytes(content)

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": uid,
        "title": title.strip() or filename,
        "category": category.strip() or "Other",
        "original_filename": filename,
        "storage_path": str(dest),
        "content_type": file.content_type or "application/octet-stream",
        "size_bytes": len(content),
        "created_at": now,
    }
    res = await db.documents.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize(doc)


@router.get("/documents")
async def list_documents(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [_serialize(doc) async for doc in db.documents.find({"user_id": current_user["id"]}).sort("created_at", -1)]


@router.get("/documents/{doc_id}/download")
async def download_document(doc_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=400, detail="Invalid document ID")
    db = get_database()
    doc = await db.documents.find_one({"_id": ObjectId(doc_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    path = Path(doc["storage_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="File missing on server")
    return FileResponse(path=str(path), filename=doc["original_filename"], media_type=doc.get("content_type"))


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=400, detail="Invalid document ID")
    db = get_database()
    doc = await db.documents.find_one({"_id": ObjectId(doc_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    Path(doc.get("storage_path", "")).unlink(missing_ok=True)
    await db.documents.delete_one({"_id": ObjectId(doc_id), "user_id": current_user["id"]})
    return {"message": "Document deleted"}
