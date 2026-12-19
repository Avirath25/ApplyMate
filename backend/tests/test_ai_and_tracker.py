import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


@pytest.mark.asyncio
async def test_smart_apply_messages_assistant_tracker_and_integrations():
    await connect_to_mongo()
    email = f"full_{uuid.uuid4().hex[:8]}@example.com"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Sneha Kulkarni",
                    "email": email,
                    "mobile_number": "+919123456789",
                    "password": "Password123!",
                    "college_name": "NITK Surathkal",
                },
            )
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            await client.patch(
                "/api/profile",
                headers=headers,
                json={
                    "academic": {
                        "usn": "221CS012",
                        "branch": "CSE",
                        "cgpa": 8.4,
                        "active_backlogs": 0,
                        "graduation_year": 2026,
                    },
                    "online_profiles": {"linkedin_url": "https://linkedin.com/in/snehak"},
                },
            )

            # Phase 6: Smart Apply (analyze-url with raw_text)
            opp_res = await client.post(
                "/api/opportunities/analyze-url",
                headers=headers,
                json={
                    "url": "https://careers.example.com/swe-2026",
                    "raw_text": "Acme Corp - Software Engineer 2026. Minimum CGPA 7.5, no active backlogs. Skills: Python, React, MongoDB. CTC 14 LPA.",
                },
            )
            assert opp_res.status_code == 201, opp_res.text
            opp = opp_res.json()
            assert opp["eligibility"]["status"] == "Eligible"
            assert opp["min_cgpa"] == 7.5

            # Phase 7: Placement message assistant
            msg_res = await client.post(
                "/api/messages/analyze",
                headers=headers,
                json={"message_text": "All students interested should submit their USN, name, CGPA and LinkedIn profile."},
            )
            assert msg_res.status_code == 200
            gen_text = msg_res.json()["generated_response"]
            assert "221CS012" in gen_text
            assert "Sneha Kulkarni" in gen_text
            assert "8.4" in gen_text
            assert "https://linkedin.com/in/snehak" in gen_text

            # Phase 8: AI Student Assistant
            chat_res = await client.post(
                "/api/assistant/chat",
                headers=headers,
                json={"message": "What is my CGPA?"},
            )
            assert chat_res.status_code == 200
            assert "8.4" in chat_res.json()["reply"]

            # Phase 9: Application tracker & notifications
            app_res = await client.post(
                "/api/applications",
                headers=headers,
                json={
                    "company_name": "Acme Corp",
                    "job_title": "Software Engineer",
                    "status": "Applied",
                    "deadline": "2026-12-30",
                },
            )
            assert app_res.status_code == 201
            app_id = app_res.json()["id"]

            patch_app = await client.patch(
                f"/api/applications/{app_id}",
                headers=headers,
                json={"status": "Interview Scheduled"},
            )
            assert patch_app.status_code == 200

            stats_res = await client.get("/api/applications/stats", headers=headers)
            assert stats_res.status_code == 200
            assert stats_res.json()["total_applications"] == 1
            assert stats_res.json()["interviews_scheduled"] == 1

            notif_res = await client.get("/api/notifications", headers=headers)
            assert notif_res.status_code == 200
            assert notif_res.json()["unread_count"] >= 2

            # Phase 10: Integrations
            int_res = await client.post(
                "/api/integrations/connect",
                headers=headers,
                json={"provider": "whatsapp", "identifier": "+919123456789", "consent_granted": True},
            )
            assert int_res.status_code == 200

            # Cleanup account
            assert (await client.delete("/api/auth/account", headers=headers)).status_code == 200
    finally:
        await close_mongo_connection()
