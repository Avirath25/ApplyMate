import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


@pytest.mark.asyncio
async def test_autofill_field_matching_and_safety():
    await connect_to_mongo()
    email = f"af_{uuid.uuid4().hex[:8]}@example.com"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Kiran Rao",
                    "email": email,
                    "mobile_number": "+919988776655",
                    "password": "Password123!",
                    "college_name": "MSRIT",
                },
            )
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            await client.patch(
                "/api/profile",
                headers=headers,
                json={
                    "academic": {
                        "usn": "1MS22CS099",
                        "cgpa": 9.1,
                        "graduation_year": 2026,
                    },
                    "previous_education": {
                        "tenth": {"percentage_or_cgpa": "94.5"},
                        "twelfth": {"percentage": 92.0},
                    },
                },
            )

            res = await client.post(
                "/api/autofill/analyze",
                headers=headers,
                json={
                    "page_url": "https://docs.google.com/forms/d/e/test/viewform",
                    "fields": [
                        {"field_id": "f1", "label": "Candidate Name", "input_type": "text"},
                        {"field_id": "f2", "label": "University Seat Number", "input_type": "text"},
                        {"field_id": "f3", "label": "Aggregate CGPA", "input_type": "text"},
                        {"field_id": "f4", "label": "Contact Number", "input_type": "tel"},
                        {"field_id": "f5", "label": "Graduation Year", "input_type": "select"},
                        {"field_id": "f6", "label": "10th Standard Marks (%)", "input_type": "text"},
                        {"field_id": "f7", "label": "PU / 12th Standard Marks (%)", "input_type": "text"},
                        {"field_id": "f8", "label": "LinkedIn Profile", "input_type": "url"},
                        {"field_id": "f9", "label": "Why do you want to join?", "input_type": "textarea"},
                    ],
                },
            )
            assert res.status_code == 200
            data = res.json()
            assert data["total_fields"] == 9
            assert data["matched_count"] == 7
            assert data["missing_in_profile_count"] == 1

            by_id = {m["field_id"]: m for m in data["mappings"]}
            assert by_id["f1"]["value"] == "Kiran Rao"
            assert by_id["f2"]["value"] == "1MS22CS099"
            assert by_id["f3"]["value"] == "9.1"
            assert by_id["f3"]["requires_confirmation"] is True
            assert by_id["f4"]["value"] == "+919988776655"
            assert by_id["f5"]["value"] == "2026"
            assert by_id["f6"]["value"] == "94.5"
            assert by_id["f7"]["value"] == "92.0"
            assert by_id["f8"]["status"] == "missing_in_profile"
            assert by_id["f9"]["status"] == "unrecognized"

            assert (await client.delete("/api/auth/account", headers=headers)).status_code == 200
    finally:
        await close_mongo_connection()
