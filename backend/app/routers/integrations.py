from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.database import get_database
from app.core.security import get_current_user, log_audit_event
from app.services.placement_capture import process_and_store_capture
from app.services.whatsapp_service import (
    extract_whatsapp_messages,
    find_consented_user_by_phone,
    verify_whatsapp_signature,
)

router = APIRouter(prefix="/integrations", tags=["Integrations"])
whatsapp_router = APIRouter(prefix="/whatsapp", tags=["WhatsApp Webhook"])


class ConnectIntegrationRequest(BaseModel):
    provider: Literal["whatsapp", "email", "chrome_extension"]
    identifier: Optional[str] = None  # e.g., verified phone number or email
    consent_granted: bool = False


@router.get("")
async def list_integrations(current_user: Dict[str, Any] = Depends(get_current_user)):
    settings = get_settings()
    db = get_database()
    uid = current_user["id"]

    user_integrations = {
        doc["provider"]: {
            "id": str(doc["_id"]),
            "provider": doc["provider"],
            "identifier": doc.get("identifier"),
            "consent_granted": doc.get("consent_granted", False),
            "connected_at": doc.get("connected_at"),
        }
        async for doc in db.integrations.find({"user_id": uid})
    }

    return {
        "server_capabilities": {
            "whatsapp_cloud_api_configured": bool(settings.WHATSAPP_ACCESS_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID),
            "smtp_email_configured": bool(settings.SMTP_HOST and settings.SMTP_USER),
            "ai_provider": settings.AI_PROVIDER,
        },
        "connected": user_integrations,
    }


@router.post("/connect")
async def connect_integration(payload: ConnectIntegrationRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not payload.consent_granted:
        raise HTTPException(
            status_code=400,
            detail="Explicit student consent is required before connecting an integration.",
        )
    db = get_database()
    uid = current_user["id"]
    now = datetime.now(timezone.utc)
    await db.integrations.update_one(
        {"user_id": uid, "provider": payload.provider},
        {
            "$set": {
                "user_id": uid,
                "provider": payload.provider,
                "identifier": payload.identifier,
                "consent_granted": True,
                "connected_at": now,
            }
        },
        upsert=True,
    )
    await log_audit_event(uid, "integration.connect", {"provider": payload.provider})
    return {"message": f"{payload.provider} integration connected.", "provider": payload.provider}


@router.delete("/{provider}")
async def disconnect_integration(provider: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    await db.integrations.delete_one({"user_id": current_user["id"], "provider": provider})
    await log_audit_event(current_user["id"], "integration.disconnect", {"provider": provider})
    return {"message": f"{provider} integration disconnected."}


@router.get("/whatsapp/webhook")
@whatsapp_router.get("/webhook")
async def verify_whatsapp_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Official Meta WhatsApp Business Cloud API webhook verification endpoint."""
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        return PlainTextResponse(content=hub_challenge or "", status_code=200)
    raise HTTPException(status_code=403, detail="Webhook verification failed.")


@router.post("/whatsapp/webhook")
@whatsapp_router.post("/webhook")
async def receive_whatsapp_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(None, alias="X-Hub-Signature-256"),
):
    """
    Receives official WhatsApp Business Cloud API webhook events.
    Verifies HMAC signature when WHATSAPP_APP_SECRET is configured, matches consented sender,
    and feeds forwarded placement messages into the Smart Placement Inbox pipeline.
    """
    settings = get_settings()
    raw_body = await request.body()

    if settings.WHATSAPP_APP_SECRET:
        if not verify_whatsapp_signature(raw_body, x_hub_signature_256, settings.WHATSAPP_APP_SECRET):
            raise HTTPException(status_code=403, detail="Invalid WhatsApp webhook signature.")

    if not settings.WHATSAPP_ACCESS_TOKEN and not settings.WHATSAPP_APP_SECRET:
        return {"status": "ignored", "reason": "WhatsApp Business credentials not configured."}

    body = await request.json()
    messages = extract_whatsapp_messages(body)
    processed = 0
    unrecognized_senders = 0

    for sender_phone, text in messages:
        user_id = await find_consented_user_by_phone(sender_phone)
        if not user_id:
            unrecognized_senders += 1
            continue
        await process_and_store_capture(user_id=user_id, message_text=text, source="whatsapp_forward")
        processed += 1

    return {
        "status": "received",
        "messages_found": len(messages),
        "processed": processed,
        "unrecognized_senders": unrecognized_senders,
    }
