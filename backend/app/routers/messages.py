from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user
from app.services.ai_service import (
    analyze_placement_message,
    check_student_eligibility,
    generate_message_response,
)
from app.services.placement_eligibility import evaluate_placement_eligibility
from app.services.placement_parser import parse_placement_message

router = APIRouter(prefix="/messages", tags=["Placement Message Assistant"])


class MessageAnalyzeRequest(BaseModel):
    message_text: str = Field(..., min_length=3, max_length=10000)
    source: str = "manual_paste"


class GenerateResponseRequest(BaseModel):
    message_text: str = Field(..., min_length=3, max_length=10000)
    requested_fields: List[Dict[str, str]] | None = None


@router.post("/analyze")
async def analyze_message(payload: MessageAnalyzeRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    default_resume = await db.resumes.find_one({"user_id": uid, "is_default": True})

    analysis = analyze_placement_message(payload.message_text)
    eligibility = None
    if analysis["min_cgpa"] is not None or analysis["max_backlogs"] is not None:
        eligibility = check_student_eligibility(
            {"min_cgpa": analysis["min_cgpa"], "max_backlogs": analysis["max_backlogs"]},
            profile,
        )

    generated = generate_message_response(analysis["requested_fields"], profile, default_resume)
    response_text = generated["response_text"]
    detected_opportunity = None

    # If the pasted text is a job/placement announcement rather than a field request,
    # extract opportunity details, check eligibility, and build a clear summary instead of leaving it blank.
    if not response_text.strip():
        parsed = await parse_placement_message(payload.message_text)
        if parsed["is_placement"] and parsed["opportunities"]:
            opp = parsed["opportunities"][0]
            opp_elig = evaluate_placement_eligibility(opp, profile)
            detected_opportunity = {
                "company_name": opp.get("company_name"),
                "job_title": opp.get("job_title"),
                "application_url": opp.get("application_url"),
                "deadline": opp.get("deadline"),
                "eligible_branches": opp.get("eligible_branches", []),
                "minimum_cgpa": opp.get("minimum_cgpa"),
                "required_skills": opp.get("required_skills", []),
                "eligibility": opp_elig,
            }
            if not eligibility:
                eligibility = {
                    "status": opp_elig["status"],
                    "reasons": [b["explanation"] for b in opp_elig.get("breakdown", [])] or [opp_elig.get("summary", "")],
                }

            lines = [
                f"Detected Placement Opportunity: {opp.get('company_name') or 'Unknown Company'}",
                f"Role: {opp.get('job_title') or 'Not specified'}",
                f"Eligibility: {opp_elig['status']}",
            ]
            if opp.get("minimum_cgpa") is not None:
                lines.append(f"Minimum CGPA: {opp['minimum_cgpa']}")
            if opp.get("eligible_branches"):
                lines.append(f"Eligible Branches: {', '.join(opp['eligible_branches'])}")
            if opp.get("deadline"):
                lines.append(f"Deadline: {opp['deadline']}")
            if opp.get("application_url"):
                lines.append(f"Application Link: {opp['application_url']}")
            lines.append("")
            lines.append("Quick Application / Coordinator Intro:")
            intro = generate_message_response(
                [
                    {"key": "full_name", "label": "Name"},
                    {"key": "usn", "label": "USN"},
                    {"key": "branch", "label": "Branch"},
                    {"key": "cgpa", "label": "CGPA"},
                    {"key": "email", "label": "Email"},
                    {"key": "primary_mobile", "label": "Mobile"},
                ],
                profile,
                default_resume,
            )
            lines.append(intro["response_text"])
            response_text = "\n".join(lines)
        else:
            response_text = (
                "No specific student details (like Name, USN, CGPA) or placement opportunity details were detected in this message.\n"
                "Tip: Paste a coordinator request (e.g. 'Send your name, USN, branch and CGPA') or a job announcement with company, role, and eligibility."
            )

    now = datetime.now(timezone.utc)
    record = {
        "user_id": uid,
        "message_text": payload.message_text,
        "source": payload.source,
        "analysis": analysis,
        "eligibility": eligibility,
        "detected_opportunity": detected_opportunity,
        "generated_response": response_text,
        "missing_fields": generated["missing_fields"],
        "created_at": now,
    }
    res = await db.message_requests.insert_one(record)
    record["id"] = str(res.inserted_id)
    record.pop("_id", None)
    return record


@router.post("/generate-response")
async def generate_response(payload: GenerateResponseRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    default_resume = await db.resumes.find_one({"user_id": uid, "is_default": True})

    fields = payload.requested_fields
    if fields is None:
        fields = analyze_placement_message(payload.message_text)["requested_fields"]

    return generate_message_response(fields, profile, default_resume)


@router.get("/history")
async def get_message_history(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    items = []
    async for doc in db.message_requests.find({"user_id": current_user["id"]}).sort("created_at", -1).limit(30):
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)
    return items
