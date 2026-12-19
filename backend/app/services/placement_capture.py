from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.database import get_database
from app.services.placement_deduplication import (
    compute_content_hash,
    compute_opportunity_dedup_key,
)
from app.services.placement_eligibility import evaluate_placement_eligibility
from app.services.placement_parser import parse_placement_message, sanitize_untrusted_text


async def process_and_store_capture(
    user_id: str,
    message_text: str,
    source: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Unified pipeline for WhatsApp forwarding, WhatsApp Web extension capture,
    and manual message/link/document submission.
    """
    db = get_database()
    sanitized = sanitize_untrusted_text(message_text)
    content_hash = compute_content_hash(sanitized)
    now = datetime.now(timezone.utc)

    # Check if exact message already captured for this user
    existing_msg = await db.captured_messages.find_one({"user_id": user_id, "content_hash": content_hash})
    if existing_msg:
        return {
            "duplicate_message": True,
            "captured_message_id": str(existing_msg["_id"]),
            "is_placement": existing_msg.get("processing_status") == "processed",
            "opportunities_created": 0,
            "opportunities_duplicate": len(existing_msg.get("opportunity_ids", [])),
            "opportunities": [],
            "message": "Duplicate message detected; already in your Placement Inbox.",
        }

    parsed = await parse_placement_message(sanitized)
    profile = await db.student_profiles.find_one({"user_id": user_id}) or {}

    msg_doc = {
        "user_id": user_id,
        "source": source,
        "message_text": sanitized[:10000],
        "content_hash": content_hash,
        "extracted_urls": parsed.get("extracted_urls", []),
        "attachments": attachments or [],
        "processing_status": "processed" if parsed["is_placement"] else "non_placement",
        "processing_error": None if parsed["is_placement"] else parsed.get("reason"),
        "opportunity_ids": [],
        "created_at": now,
    }
    msg_res = await db.captured_messages.insert_one(msg_doc)
    msg_id = str(msg_res.inserted_id)

    if not parsed["is_placement"]:
        return {
            "duplicate_message": False,
            "captured_message_id": msg_id,
            "is_placement": False,
            "opportunities_created": 0,
            "opportunities_duplicate": 0,
            "opportunities": [],
            "message": parsed.get("reason", "Not a placement notification."),
        }

    created_opps: List[Dict[str, Any]] = []
    duplicate_opps = 0

    for opp in parsed["opportunities"]:
        dedup_key = compute_opportunity_dedup_key(
            opp.get("company_name"),
            opp.get("job_title"),
            opp.get("application_url"),
        )
        existing_opp = await db.placement_inbox.find_one({"user_id": user_id, "dedup_key": dedup_key})
        if existing_opp:
            duplicate_opps += 1
            continue

        eligibility = evaluate_placement_eligibility(opp, profile)
        inbox_doc = {
            "user_id": user_id,
            "captured_message_id": msg_id,
            "dedup_key": dedup_key,
            "company_name": opp.get("company_name") or "Placement Opportunity",
            "job_title": opp.get("job_title") or "Placement / Hiring Role",
            "job_description": opp.get("job_description"),
            "eligibility_requirements": {
                "eligible_branches": opp.get("eligible_branches", []),
                "minimum_cgpa": opp.get("minimum_cgpa"),
                "active_backlogs_allowed": opp.get("active_backlogs_allowed"),
                "graduation_years": opp.get("graduation_years", []),
                "required_skills": opp.get("required_skills", []),
                "required_documents": opp.get("required_documents", []),
            },
            "application_url": opp.get("application_url"),
            "extracted_urls": opp.get("extracted_urls", []),
            "deadline": opp.get("deadline"),
            "salary": opp.get("salary_stipend"),
            "location": opp.get("job_location"),
            "source": source,
            "source_message": sanitized[:2000],
            "eligibility_result": eligibility,
            "missing_information": opp.get("missing_information", []),
            "confidence": opp.get("confidence", 0.5),
            "status": "New",
            "created_at": now,
            "updated_at": now,
        }
        ins = await db.placement_inbox.insert_one(inbox_doc)
        opp_id = str(ins.inserted_id)
        inbox_doc["id"] = opp_id
        inbox_doc.pop("_id", None)
        created_opps.append(inbox_doc)

        # Create in-app notification for each newly detected opportunity
        await db.notifications.insert_one(
            {
                "user_id": user_id,
                "title": f"New Placement Opportunity: {inbox_doc['company_name']}",
                "message": (
                    f"{inbox_doc['job_title']} • Eligibility: {eligibility['status']}"
                    + (f" • Deadline: {inbox_doc['deadline']}" if inbox_doc.get("deadline") else "")
                ),
                "type": "placement_inbox",
                "opportunity_id": opp_id,
                "is_read": False,
                "created_at": now,
            }
        )

    await db.captured_messages.update_one(
        {"_id": msg_res.inserted_id},
        {"$set": {"opportunity_ids": [o["id"] for o in created_opps]}},
    )

    return {
        "duplicate_message": False,
        "captured_message_id": msg_id,
        "is_placement": True,
        "opportunities_created": len(created_opps),
        "opportunities_duplicate": duplicate_opps,
        "opportunities": created_opps,
        "message": f"Processed {len(created_opps)} new opportunity(ies)."
        + (f" ({duplicate_opps} duplicate skipped)" if duplicate_opps else ""),
    }
