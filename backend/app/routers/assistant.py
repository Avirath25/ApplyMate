from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user
from app.services.ai_service import answer_student_assistant

router = APIRouter(prefix="/assistant", tags=["AI Student Assistant"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


@router.post("/chat")
async def chat_with_assistant(payload: ChatRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    profile = await db.student_profiles.find_one({"user_id": uid}) or {}
    default_resume = await db.resumes.find_one({"user_id": uid, "is_default": True})
    projects = [p async for p in db.projects.find({"user_id": uid})]
    certifications = [c async for c in db.certifications.find({"user_id": uid})]
    applications = [a async for a in db.applications.find({"user_id": uid}).sort("created_at", -1)]
    inbox_opportunities = [o async for o in db.placement_inbox.find({"user_id": uid}).sort("created_at", -1)]
    resumes_count = await db.resumes.count_documents({"user_id": uid})

    reply = await answer_student_assistant(
        question=payload.message,
        profile=profile,
        default_resume=default_resume,
        applications_count=len(applications),
        resumes_count=resumes_count,
        projects=projects,
        certifications=certifications,
        applications=applications,
        inbox_opportunities=inbox_opportunities,
    )

    now = datetime.now(timezone.utc)
    await db.conversations.insert_many(
        [
            {"user_id": uid, "role": "user", "content": payload.message, "created_at": now, "updated_at": now},
            {"user_id": uid, "role": "assistant", "content": reply, "created_at": now, "updated_at": now},
        ]
    )

    return {"reply": reply, "timestamp": now}


@router.get("/history")
async def get_chat_history(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    items = []
    async for doc in db.conversations.find({"user_id": current_user["id"]}).sort("created_at", 1).limit(100):
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)
    return items


@router.delete("/history")
async def clear_chat_history(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    await db.conversations.delete_many({"user_id": current_user["id"]})
    return {"message": "Conversation history cleared."}
