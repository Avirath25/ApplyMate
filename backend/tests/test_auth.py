import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


@pytest.mark.asyncio
async def test_auth_full_lifecycle():
    await connect_to_mongo()
    email = f"student_{uuid.uuid4().hex[:8]}@example.com"
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Register
            reg_res = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Aarav Sharma",
                    "email": email,
                    "mobile_number": "+919876543210",
                    "password": "StrongPassword123!",
                    "college_name": "RV College of Engineering",
                },
            )
            assert reg_res.status_code == 201, reg_res.text
            reg_data = reg_res.json()
            assert "access_token" in reg_data
            assert "refresh_token" in reg_data
            assert reg_data["user"]["email"] == email

            # 2. Duplicate registration blocked
            dup_res = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Aarav Sharma",
                    "email": email,
                    "mobile_number": "+919876543210",
                    "password": "StrongPassword123!",
                    "college_name": "RV College of Engineering",
                },
            )
            assert dup_res.status_code == 409

            # 3. Protected endpoint without token -> 401
            unauth_res = await client.get("/api/auth/me")
            assert unauth_res.status_code == 401

            # 4. Protected endpoint with token -> 200
            headers = {"Authorization": f"Bearer {reg_data['access_token']}"}
            me_res = await client.get("/api/auth/me", headers=headers)
            assert me_res.status_code == 200
            assert me_res.json()["full_name"] == "Aarav Sharma"

            # 5. Non-existent account -> 404 with clear message
            no_acct = await client.post(
                "/api/auth/login",
                json={"email": "nonexistent_user@example.com", "password": "Password123!"},
            )
            assert no_acct.status_code == 404
            assert "not been created" in no_acct.json()["detail"].lower()

            # 6. Wrong password -> 401
            bad_login = await client.post(
                "/api/auth/login",
                json={"email": email, "password": "WrongPassword!"},
            )
            assert bad_login.status_code == 401

            # 6. Login -> 200
            login_res = await client.post(
                "/api/auth/login",
                json={"email": email, "password": "StrongPassword123!"},
            )
            assert login_res.status_code == 200
            refresh_tok = login_res.json()["refresh_token"]

            # 7. Refresh token rotation
            ref_res = await client.post("/api/auth/refresh", json={"refresh_token": refresh_tok})
            assert ref_res.status_code == 200
            new_refresh = ref_res.json()["refresh_token"]
            new_access = ref_res.json()["access_token"]

            # Old refresh token is now revoked
            old_ref_res = await client.post("/api/auth/refresh", json={"refresh_token": refresh_tok})
            assert old_ref_res.status_code == 401

            # 8. Forgot & Reset password
            fp_res = await client.post("/api/auth/forgot-password", json={"email": email})
            assert fp_res.status_code == 200
            reset_tok = fp_res.json().get("dev_reset_token")
            assert reset_tok

            rp_res = await client.post(
                "/api/auth/reset-password",
                json={"token": reset_tok, "new_password": "NewPassword456!"},
            )
            assert rp_res.status_code == 200

            # Login with new password
            login2 = await client.post(
                "/api/auth/login",
                json={"email": email, "password": "NewPassword456!"},
            )
            assert login2.status_code == 200

            # 9. Export data
            exp_res = await client.get(
                "/api/auth/export-data",
                headers={"Authorization": f"Bearer {new_access}"},
            )
            assert exp_res.status_code == 200
            assert exp_res.json()["profile"]["personal"]["email"] == email

            # 10. Logout & Delete account cleanup
            out_res = await client.post(
                "/api/auth/logout",
                json={"refresh_token": new_refresh},
                headers={"Authorization": f"Bearer {new_access}"},
            )
            assert out_res.status_code == 200

            del_res = await client.delete(
                "/api/auth/account",
                headers={"Authorization": f"Bearer {new_access}"},
            )
            assert del_res.status_code == 200
    finally:
        await close_mongo_connection()
