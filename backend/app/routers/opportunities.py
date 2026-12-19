from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user
from app.services.ai_service import check_student_eligibility, extract_opportunity_details

router = APIRouter(prefix="/opportunities", tags=["Smart Apply & Opportunities"])


class AnalyzeUrlRequest(BaseModel):
    url: str = Field(..., min_length=8)
    raw_text: Optional[str] = None  # Optional fallback if site blocks scraping


class OpportunityCreate(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=150)
    job_title: str = Field(..., min_length=1, max_length=150)
    job_location: Optional[str] = None
    salary_stipend: Optional[str] = None
    min_cgpa: Optional[float] = None
    max_backlogs: Optional[int] = None
    graduation_year: Optional[int] = None
    eligible_branches: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    deadline: Optional[str] = None
    application_url: Optional[str] = None
    job_description: Optional[str] = None


def _serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


@router.post("/analyze-url", status_code=status.HTTP_201_CREATED)
async def analyze_opportunity_url(
    payload: AnalyzeUrlRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    parsed_url = urlparse(payload.url.strip())
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise HTTPException(status_code=400, detail="Please provide a valid http/https application URL.")

    page_title = ""
    extracted_text = payload.raw_text or ""
    fetch_warning = None

    if not extracted_text:
        try:
            async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
                resp = await client.get(payload.url.strip(), headers={"User-Agent": "ApplyMate/1.0"})
                if resp.status_code == 200 and "text/html" in resp.headers.get("content-type", ""):
                    soup = BeautifulSoup(resp.text, "html.parser")
                    page_title = soup.title.string.strip() if soup.title and soup.title.string else parsed_url.netloc
                    for tag in soup(["script", "style", "noscript"]):
                        tag.decompose()
                    extracted_text = " ".join(soup.get_text(" ", strip=True).split())
                else:
                    fetch_warning = f"Website returned status {resp.status_code}; saved link for manual review."
        except Exception:
            fetch_warning = "Could not fetch page content automatically (site may require login or restrict bots)."

    details = extract_opportunity_details(payload.url.strip(), page_title or parsed_url.netloc, extracted_text)

    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    eligibility = check_student_eligibility(details, profile)

    now = datetime.now(timezone.utc)
    doc = {
        **details,
        "user_id": uid,
        "source_domain": parsed_url.netloc,
        "eligibility": eligibility,
        "fetch_warning": fetch_warning,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.opportunities.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize(doc)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_opportunity(payload: OpportunityCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    opp_data = payload.model_dump()
    eligibility = check_student_eligibility(opp_data, profile)
    now = datetime.now(timezone.utc)
    doc = {**opp_data, "user_id": uid, "eligibility": eligibility, "created_at": now, "updated_at": now}
    res = await db.opportunities.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize(doc)


@router.get("")
async def list_opportunities(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    return [_serialize(d) async for d in db.opportunities.find({"user_id": current_user["id"]}).sort("created_at", -1)]


@router.get("/{opp_id}")
async def get_opportunity(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    doc = await db.opportunities.find_one({"_id": ObjectId(opp_id), "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return _serialize(doc)


@router.post("/{opp_id}/check-eligibility")
async def recheck_eligibility(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    uid = current_user["id"]
    doc = await db.opportunities.find_one({"_id": ObjectId(opp_id), "user_id": uid})
    if not doc:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    eligibility = check_student_eligibility(doc, profile)
    await db.opportunities.update_one(
        {"_id": ObjectId(opp_id)},
        {"$set": {"eligibility": eligibility, "updated_at": datetime.now(timezone.utc)}},
    )
    return eligibility


@router.delete("/{opp_id}")
async def delete_opportunity(opp_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(opp_id):
        raise HTTPException(status_code=400, detail="Invalid opportunity ID")
    db = get_database()
    res = await db.opportunities.delete_one({"_id": ObjectId(opp_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return {"message": "Opportunity deleted"}
