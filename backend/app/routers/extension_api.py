from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.core.database import get_database
from app.core.security import get_current_user
from app.services.placement_capture import process_and_store_capture

router = APIRouter(prefix="/extension", tags=["Chrome Extension"])


class ExtensionCaptureRequest(BaseModel):
    message_text: str = Field(..., min_length=3, max_length=15000)
    page_url: Optional[str] = None
    extension_version: str = "1.1.0"


class ExtensionConnectRequest(BaseModel):
    extension_version: str = "1.1.0"


@router.get("/status")
async def get_extension_status(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    uid = current_user["id"]
    conn = await db.extension_connections.find_one({"user_id": uid})
    captured_count = await db.captured_messages.count_documents({"user_id": uid, "source": "whatsapp_web_capture"})
    autofill_count = await db.autofill_history.count_documents({"user_id": uid})

    return {
        "connection_status": conn.get("connection_status", "disconnected") if conn else "disconnected",
        "extension_version": conn.get("extension_version") if conn else None,
        "last_connected_at": conn.get("last_connected_at") if conn else None,
        "whatsapp_web_captures": captured_count,
        "autofill_sessions": autofill_count,
    }


@router.post("/connect")
async def connect_extension(
    payload: ExtensionConnectRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    uid = current_user["id"]
    now = datetime.now(timezone.utc)
    await db.extension_connections.update_one(
        {"user_id": uid},
        {
            "$set": {
                "user_id": uid,
                "extension_version": payload.extension_version,
                "connection_status": "connected",
                "last_connected_at": now,
            }
        },
        upsert=True,
    )
    return {"connection_status": "connected", "extension_version": payload.extension_version, "last_connected_at": now}


@router.post("/disconnect")
async def disconnect_extension(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    await db.extension_connections.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"connection_status": "disconnected", "last_connected_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return {"connection_status": "disconnected"}


@router.post("/capture-message", status_code=status.HTTP_201_CREATED)
async def capture_from_extension(
    payload: ExtensionCaptureRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_database()
    uid = current_user["id"]
    now = datetime.now(timezone.utc)
    await db.extension_connections.update_one(
        {"user_id": uid},
        {
            "$set": {
                "user_id": uid,
                "extension_version": payload.extension_version,
                "connection_status": "connected",
                "last_connected_at": now,
            }
        },
        upsert=True,
    )

    return await process_and_store_capture(
        user_id=uid,
        message_text=payload.message_text,
        source="whatsapp_web_capture",
        attachments=[{"page_url": payload.page_url}] if payload.page_url else None,
    )
