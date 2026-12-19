import hashlib
import hmac
import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.database import get_database


def verify_whatsapp_signature(raw_body: bytes, signature_header: Optional[str], app_secret: str) -> bool:
    """
    Verify Meta WhatsApp Cloud API X-Hub-Signature-256 header.
    If app_secret is not configured, signature verification fails closed when header is checked.
    """
    if not app_secret or not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.split("sha256=", 1)[1].strip()
    return hmac.compare_digest(expected, provided)


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D+", "", phone or "")


def extract_whatsapp_messages(payload: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Extract (sender_phone, message_text) pairs from Meta WhatsApp Cloud API webhook payload."""
    results: List[Tuple[str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                sender = msg.get("from", "")
                msg_type = msg.get("type", "")
                text = ""
                if msg_type == "text":
                    text = (msg.get("text") or {}).get("body", "")
                elif msg_type == "button":
                    text = (msg.get("button") or {}).get("text", "")
                elif msg_type == "interactive":
                    inter = msg.get("interactive") or {}
                    text = (inter.get("button_reply") or {}).get("title", "") or (
                        inter.get("list_reply") or {}
                    ).get("title", "")
                if sender and text:
                    results.append((sender, text))
    return results


async def find_consented_user_by_phone(sender_phone: str) -> Optional[str]:
    """Match an incoming WhatsApp sender to a consented ApplyMate user account."""
    db = get_database()
    norm_sender = normalize_phone(sender_phone)
    if not norm_sender:
        return None
    async for doc in db.integrations.find({"provider": "whatsapp", "consent_granted": True}):
        ident = normalize_phone(doc.get("identifier") or "")
        if ident and (ident == norm_sender or ident.endswith(norm_sender[-10:]) or norm_sender.endswith(ident[-10:])):
            return doc["user_id"]
    return None
