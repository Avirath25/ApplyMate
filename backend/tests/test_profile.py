import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


@pytest.mark.asyncio
async def test_profile_crud_and_completion():
    await connect_to_mongo()
    email = f"prof_{uuid.uuid4().hex[:8]}@example.com"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Priya Nair",
                    "email": email,
                    "mobile_number": "+919800112233",
                    "password": "Password123!",
                    "college_name": "BMS College of Engineering",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # Initial profile seeded from registration
            prof_res = await client.get("/api/profile", headers=headers)
            assert prof_res.status_code == 200
            prof = prof_res.json()
            assert prof["personal"]["full_name"] == "Priya Nair"
            assert prof["academic"]["college_name"] == "BMS College of Engineering"
            initial_pct = prof["completion"]["completion_percentage"]
            assert initial_pct < 100

            # Patch academic & online profiles
            patch_res = await client.patch(
                "/api/profile",
                headers=headers,
                json={
                    "academic": {
                        "usn": "1BM22CS045",
                        "degree": "B.E.",
                        "branch": "Computer Science and Engineering",
                        "graduation_year": 2026,
                        "cgpa": 8.95,
                        "active_backlogs": 0,
                    },
                    "online_profiles": {
                        "linkedin_url": "https://linkedin.com/in/priyanair",
                        "github_url": "https://github.com/priyanair",
                    },
                    "professional": {
                        "technical_skills": ["Python", "FastAPI", "React", "MongoDB"],
                    },
                },
            )
            assert patch_res.status_code == 200
            updated = patch_res.json()
            assert updated["academic"]["usn"] == "1BM22CS045"
            assert updated["academic"]["cgpa"] == 8.95
            assert updated["completion"]["completion_percentage"] > initial_pct

            # Add project
            proj_res = await client.post(
                "/api/profile/projects",
                headers=headers,
                json={
                    "title": "ApplyMate",
                    "description": "Smart placement assistant",
                    "tech_stack": ["FastAPI", "React", "MongoDB"],
                },
            )
            assert proj_res.status_code == 201
            proj_id = proj_res.json()["id"]

            # Add certification
            cert_res = await client.post(
                "/api/profile/certifications",
                headers=headers,
                json={"name": "AWS Cloud Practitioner", "issuer": "Amazon"},
            )
            assert cert_res.status_code == 201
            cert_id = cert_res.json()["id"]

            # Add academic record
            acad_res = await client.post(
                "/api/profile/academics",
                headers=headers,
                json={
                    "level": "10th",
                    "institution_name": "National Public School",
                    "board_or_university": "CBSE",
                    "passing_year": 2020,
                    "score": "95.4%",
                },
            )
            assert acad_res.status_code == 201
            acad_id = acad_res.json()["id"]

            # Cleanup sub-items and account
            assert (await client.delete(f"/api/profile/projects/{proj_id}", headers=headers)).status_code == 200
            assert (await client.delete(f"/api/profile/certifications/{cert_id}", headers=headers)).status_code == 200
            assert (await client.delete(f"/api/profile/academics/{acad_id}", headers=headers)).status_code == 200
            assert (await client.delete("/api/auth/account", headers=headers)).status_code == 200
    finally:
        await close_mongo_connection()
