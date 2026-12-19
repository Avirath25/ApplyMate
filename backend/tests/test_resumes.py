import io
import uuid
import pytest
from docx import Document as DocxDocument
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


def _make_sample_docx() -> bytes:
    doc = DocxDocument()
    doc.add_paragraph("Rohan Verma")
    doc.add_paragraph("Email: rohan.verma@example.com | Phone: +91 9876543210")
    doc.add_paragraph("LinkedIn: https://linkedin.com/in/rohanverma")
    doc.add_paragraph("GitHub: https://github.com/rohanverma")
    doc.add_paragraph("Education: B.E. Computer Science, CGPA 8.7")
    doc.add_paragraph("Skills: Python, FastAPI, React, MongoDB, Docker")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_resume_upload_extract_and_delete():
    await connect_to_mongo()
    email = f"res_{uuid.uuid4().hex[:8]}@example.com"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Rohan Verma",
                    "email": email,
                    "mobile_number": "+919876543210",
                    "password": "Password123!",
                    "college_name": "PES University",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # Reject unsupported extension
            bad_res = await client.post(
                "/api/resumes/upload",
                headers=headers,
                files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
                data={"label": "Bad"},
            )
            assert bad_res.status_code == 400

            # Upload valid DOCX resume
            docx_bytes = _make_sample_docx()
            up_res = await client.post(
                "/api/resumes/upload",
                headers=headers,
                files={"file": ("rohan_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"label": "Software Developer Resume", "is_default": "true"},
            )
            assert up_res.status_code == 201, up_res.text
            res_data = up_res.json()
            resume_id = res_data["id"]
            assert res_data["is_default"] is True
            assert res_data["label"] == "Software Developer Resume"

            # Extract details for review
            ext_res = await client.post(f"/api/resumes/{resume_id}/extract", headers=headers)
            assert ext_res.status_code == 200
            extracted = ext_res.json()["extracted"]
            assert extracted["email"] == "rohan.verma@example.com"
            assert "Python" in extracted["skills"]
            assert "React" in extracted["skills"]
            assert ext_res.json()["requires_confirmation"] is True

            # Download resume
            dl_res = await client.get(f"/api/resumes/{resume_id}/download", headers=headers)
            assert dl_res.status_code == 200
            assert len(dl_res.content) == len(docx_bytes)

            # Delete resume & cleanup account
            assert (await client.delete(f"/api/resumes/{resume_id}", headers=headers)).status_code == 200
            assert (await client.delete("/api/auth/account", headers=headers)).status_code == 200
    finally:
        await close_mongo_connection()
