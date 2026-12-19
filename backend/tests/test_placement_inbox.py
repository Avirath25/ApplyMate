import hashlib
import hmac
import json
import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app
from app.services.placement_parser import is_safe_public_url


@pytest.mark.asyncio
async def test_placement_inbox_capture_dedup_eligibility_extension_and_whatsapp():
    await connect_to_mongo()
    email = f"inbox_{uuid.uuid4().hex[:8]}@example.com"
    phone = f"+9197{uuid.uuid4().hex[:8]}"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Ananya Rao",
                    "email": email,
                    "mobile_number": phone,
                    "password": "Password123!",
                    "college_name": "RVCE",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            await client.patch(
                "/api/profile",
                headers=headers,
                json={
                    "academic": {
                        "usn": "1RV23IS015",
                        "branch": "ISE",
                        "cgpa": 8.2,
                        "active_backlogs": 0,
                        "graduation_year": 2027,
                    }
                },
            )

            # 1. SSRF URL guard unit check
            assert is_safe_public_url("https://example.com/apply") is True
            assert is_safe_public_url("http://127.0.0.1:8000/secret") is False
            assert is_safe_public_url("http://169.254.169.254/latest/meta-data") is False
            assert is_safe_public_url("javascript:alert(1)") is False

            # 2. Unrelated conversation should NOT create an opportunity
            unrel = await client.post(
                "/api/placement-inbox/capture",
                headers=headers,
                json={"message_text": "Hey everyone, what time is lunch today?", "source": "manual_submission"},
            )
            assert unrel.status_code == 201
            assert unrel.json()["is_placement"] is False
            assert unrel.json()["opportunities_created"] == 0

            # 3. Valid placement message -> Eligible
            msg = (
                "ABC Technologies is hiring freshers.\n"
                "Eligible branches: CSE, ISE and ECE.\n"
                "Minimum CGPA: 7.0.\n"
                "No active backlogs.\n"
                "Graduation year: 2027.\n"
                "Apply here: https://example.com/application\n"
                "Last date: 20 December."
            )
            cap1 = await client.post(
                "/api/placement-inbox/capture",
                headers=headers,
                json={"message_text": msg, "source": "manual_submission"},
            )
            assert cap1.status_code == 201
            d1 = cap1.json()
            assert d1["is_placement"] is True
            assert d1["opportunities_created"] == 1
            opp1 = d1["opportunities"][0]
            assert opp1["eligibility_result"]["status"] == "Eligible"
            opp1_id = opp1["id"]

            # 4. Duplicate message rejected cleanly
            dup = await client.post(
                "/api/placement-inbox/capture",
                headers=headers,
                json={"message_text": msg, "source": "manual_submission"},
            )
            assert dup.status_code == 201
            assert dup.json()["duplicate_message"] is True
            assert dup.json()["opportunities_created"] == 0

            # 5. Extension capture (Not Eligible due to CGPA 9.5)
            ext_cap = await client.post(
                "/api/extension/capture-message",
                headers=headers,
                json={
                    "message_text": "XYZ Corp Campus Drive\nRole: Backend Engineer\nMinimum CGPA: 9.5\nApply: https://xyz.example.com/jobs/1",
                    "page_url": "https://web.whatsapp.com",
                },
            )
            assert ext_cap.status_code == 201
            assert ext_cap.json()["opportunities"][0]["eligibility_result"]["status"] == "Not Eligible"

            ext_status = await client.get("/api/extension/status", headers=headers)
            assert ext_status.status_code == 200
            assert ext_status.json()["connection_status"] == "connected"
            assert ext_status.json()["whatsapp_web_captures"] == 1

            # 6. Mark as Applied -> appears in Application Tracker
            mark_res = await client.post(f"/api/placement-inbox/{opp1_id}/mark-applied", headers=headers, json={})
            assert mark_res.status_code == 200
            apps = await client.get("/api/applications", headers=headers)
            assert any(a["company_name"] == "ABC Technologies" for a in apps.json())

            # 7. WhatsApp webhook signature & forwarding test
            settings = get_settings()
            orig_secret = settings.WHATSAPP_APP_SECRET
            orig_token = settings.WHATSAPP_ACCESS_TOKEN
            settings.WHATSAPP_APP_SECRET = "test_whatsapp_secret"
            settings.WHATSAPP_ACCESS_TOKEN = "test_access_token"
            try:
                await client.post(
                    "/api/integrations/connect",
                    headers=headers,
                    json={"provider": "whatsapp", "identifier": phone, "consent_granted": True},
                )
                wa_payload = {
                    "entry": [
                        {
                            "changes": [
                                {
                                    "value": {
                                        "messages": [
                                            {
                                                "from": phone.lstrip("+"),
                                                "type": "text",
                                                "text": {
                                                    "body": "Delta Systems is hiring Interns. Minimum CGPA: 7.5. Apply: https://delta.example.com/intern"
                                                },
                                            }
                                        ]
                                    }
                                }
                            ]
                        }
                    ]
                }
                raw_bytes = json.dumps(wa_payload).encode("utf-8")
                bad_sig_res = await client.post(
                    "/api/whatsapp/webhook",
                    content=raw_bytes,
                    headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=invalid"},
                )
                assert bad_sig_res.status_code == 403

                good_sig = "sha256=" + hmac.new(b"test_whatsapp_secret", raw_bytes, hashlib.sha256).hexdigest()
                good_res = await client.post(
                    "/api/whatsapp/webhook",
                    content=raw_bytes,
                    headers={"Content-Type": "application/json", "X-Hub-Signature-256": good_sig},
                )
                assert good_res.status_code == 200
                assert good_res.json()["processed"] == 1

                inbox_list = await client.get("/api/placement-inbox", headers=headers)
                assert any(i["source"] == "whatsapp_forward" for i in inbox_list.json())
            finally:
                settings.WHATSAPP_APP_SECRET = orig_secret
                settings.WHATSAPP_ACCESS_TOKEN = orig_token

            # 8. Android Share source + Edit & Recheck Eligibility
            and_cap = await client.post(
                "/api/placement-inbox/capture",
                headers=headers,
                json={
                    "message_text": "NovaLabs Hiring Software Engineer. Min CGPA: 9.0. Apply: https://novalabs.example.com/jobs",
                    "source": "android_share",
                },
            )
            assert and_cap.status_code == 201
            nova_id = and_cap.json()["opportunities"][0]["id"]
            assert and_cap.json()["opportunities"][0]["eligibility_result"]["status"] == "Not Eligible"

            # Student corrects min CGPA to 7.5 -> becomes Eligible
            edit_res = await client.patch(
                f"/api/placement-inbox/{nova_id}/edit",
                headers=headers,
                json={"minimum_cgpa": 7.5},
            )
            assert edit_res.status_code == 200
            assert edit_res.json()["eligibility_result"]["status"] == "Eligible"

            # 9. Magic-byte validation rejects spoofed PDF
            bad_pdf = await client.post(
                "/api/placement-inbox/capture-files",
                headers=headers,
                files=[("files", ("fake.pdf", b"NOT_A_REAL_PDF_MZ", "application/pdf"))],
                data={"notes_text": "test", "source": "android_share"},
            )
            assert bad_pdf.status_code == 400

            # Cleanup
            assert (await client.delete("/api/auth/account", headers=headers)).status_code == 200
    finally:
        await close_mongo_connection()
