import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.database import get_database
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_current_user,
    hash_password,
    log_audit_event,
    verify_password,
)
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
limiter = Limiter(key_func=get_remote_address)


def _serialize_user(user_doc: Dict[str, Any]) -> UserResponse:
    return UserResponse(
        id=str(user_doc["_id"]),
        full_name=user_doc["full_name"],
        email=user_doc["email"],
        mobile_number=user_doc.get("mobile_number", ""),
        college_name=user_doc.get("college_name", ""),
        is_verified=user_doc.get("is_verified", False),
        created_at=user_doc["created_at"],
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register(request: Request, payload: RegisterRequest):
    db = get_database()
    normalized_email = payload.email.strip().lower()

    existing = await db.users.find_one({"email": normalized_email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    now = datetime.now(timezone.utc)
    user_doc = {
        "full_name": payload.full_name.strip(),
        "email": normalized_email,
        "mobile_number": payload.mobile_number.strip(),
        "college_name": payload.college_name.strip(),
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "is_verified": False,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    user_doc["_id"] = result.inserted_id

    # Seed initial student profile from registration details
    name_parts = payload.full_name.strip().split()
    first_name = name_parts[0] if name_parts else ""
    last_name = name_parts[-1] if len(name_parts) > 1 else ""
    middle_name = " ".join(name_parts[1:-1]) if len(name_parts) > 2 else ""

    await db.student_profiles.insert_one(
        {
            "user_id": user_id,
            "personal": {
                "full_name": payload.full_name.strip(),
                "first_name": first_name,
                "middle_name": middle_name,
                "last_name": last_name,
                "email": normalized_email,
                "primary_mobile": payload.mobile_number.strip(),
            },
            "academic": {
                "college_name": payload.college_name.strip(),
            },
            "previous_education": {},
            "professional": {
                "technical_skills": [],
                "programming_languages": [],
                "frameworks": [],
                "databases": [],
                "tools": [],
                "soft_skills": [],
                "achievements": [],
                "publications": [],
                "internships": [],
                "work_experience": [],
            },
            "online_profiles": {},
            "preferences": {
                "preferred_locations": [],
                "preferred_roles": [],
                "willing_to_relocate": True,
            },
            "created_at": now,
            "updated_at": now,
        }
    )

    await log_audit_event(user_id, "user.register", {"email": normalized_email})

    access_token = create_access_token(user_id, {"email": normalized_email})
    refresh_token = create_refresh_token(user_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=_serialize_user(user_doc),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("15/minute")
async def login(request: Request, payload: LoginRequest):
    db = get_database()
    normalized_email = payload.email.strip().lower()
    user = await db.users.find_one({"email": normalized_email})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account has not been created for this email. Please register first.",
        )

    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password. Please check your password and try again.",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    user_id = str(user["_id"])
    await log_audit_event(user_id, "user.login", {"email": normalized_email})

    access_token = create_access_token(user_id, {"email": normalized_email})
    refresh_token = create_refresh_token(user_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=_serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(payload: RefreshRequest):
    db = get_database()
    token_hash = hashlib.sha256(payload.refresh_token.encode("utf-8")).hexdigest()
    revoked = await db.revoked_tokens.find_one({"token_hash": token_hash})
    if revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked.")

    decoded = decode_refresh_token(payload.refresh_token)
    user_id = decoded.get("sub")
    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    # Rotate refresh token: revoke old one
    await db.revoked_tokens.insert_one(
        {"token_hash": token_hash, "user_id": user_id, "revoked_at": datetime.now(timezone.utc)}
    )

    access_token = create_access_token(user_id, {"email": user["email"]})
    new_refresh_token = create_refresh_token(user_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        user=_serialize_user(user),
    )


@router.post("/logout")
async def logout(payload: LogoutRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    if payload.refresh_token:
        token_hash = hashlib.sha256(payload.refresh_token.encode("utf-8")).hexdigest()
        await db.revoked_tokens.update_one(
            {"token_hash": token_hash},
            {"$set": {"token_hash": token_hash, "user_id": current_user["id"], "revoked_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
    await log_audit_event(current_user["id"], "user.logout")
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.post("/forgot-password")
@limiter.limit("5/minute")
async def forgot_password(request: Request, payload: ForgotPasswordRequest):
    db = get_database()
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    user = await db.users.find_one({"email": normalized_email})

    response: Dict[str, Any] = {
        "message": "If an account with that email exists, a password reset link has been generated."
    }
    if user:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        await db.password_resets.insert_one(
            {
                "user_id": str(user["_id"]),
                "token_hash": token_hash,
                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
                "used": False,
                "created_at": datetime.now(timezone.utc),
            }
        )
        await log_audit_event(str(user["_id"]), "user.forgot_password")
        if settings.APP_ENV == "development":
            response["dev_reset_token"] = raw_token

    return response


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest):
    db = get_database()
    token_hash = hashlib.sha256(payload.token.encode("utf-8")).hexdigest()
    reset_doc = await db.password_resets.find_one({"token_hash": token_hash, "used": False})
    if not reset_doc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    expires_at = reset_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user_id = reset_doc["user_id"]
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": datetime.now(timezone.utc)}},
    )
    await db.password_resets.update_one({"_id": reset_doc["_id"]}, {"$set": {"used": True}})
    await log_audit_event(user_id, "user.reset_password")
    return {"message": "Password has been reset successfully."}


@router.get("/export-data")
async def export_user_data(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Privacy control: export all data belonging to the authenticated student."""
    db = get_database()
    uid = current_user["id"]

    def _clean(doc: Dict[str, Any] | None) -> Any:
        if not doc:
            return None
        d = dict(doc)
        if "_id" in d:
            d["_id"] = str(d["_id"])
        d.pop("password_hash", None)
        return d

    profile = _clean(await db.student_profiles.find_one({"user_id": uid}))
    academics = [_clean(x) async for x in db.academic_records.find({"user_id": uid})]
    resumes = [_clean(x) async for x in db.resumes.find({"user_id": uid})]
    documents = [_clean(x) async for x in db.documents.find({"user_id": uid})]
    projects = [_clean(x) async for x in db.projects.find({"user_id": uid})]
    certifications = [_clean(x) async for x in db.certifications.find({"user_id": uid})]
    applications = [_clean(x) async for x in db.applications.find({"user_id": uid})]
    opportunities = [_clean(x) async for x in db.opportunities.find({"user_id": uid})]

    return {
        "user": _serialize_user(current_user).model_dump(),
        "profile": profile,
        "academic_records": academics,
        "resumes": resumes,
        "documents": documents,
        "projects": projects,
        "certifications": certifications,
        "applications": applications,
        "opportunities": opportunities,
    }


@router.delete("/account")
async def delete_account(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Privacy control: permanently delete the student account and all owned data."""
    db = get_database()
    uid = current_user["id"]
    for coll in [
        db.student_profiles,
        db.academic_records,
        db.resumes,
        db.documents,
        db.skills,
        db.projects,
        db.certifications,
        db.opportunities,
        db.applications,
        db.notifications,
        db.conversations,
        db.message_requests,
        db.integrations,
    ]:
        await coll.delete_many({"user_id": uid})

    await db.users.delete_one({"_id": ObjectId(uid)})
    await log_audit_event(uid, "user.account_deleted")
    return {"message": "Account and all associated data deleted permanently."}
