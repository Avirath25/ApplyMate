from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.core.config import get_settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> AsyncIOMotorDatabase:
    global _client, _db
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    _db = _client[settings.MONGODB_DB_NAME]
    await _db.command("ping")
    await ensure_indexes(_db)
    return _db


async def close_mongo_connection() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None


def get_database() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database connection has not been initialized.")
    return _db


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create indexes across the 16 ApplyMate MongoDB collections."""
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.student_profiles.create_index([("user_id", ASCENDING)], unique=True)
    await db.academic_records.create_index([("user_id", ASCENDING), ("level", ASCENDING)])
    await db.resumes.create_index([("user_id", ASCENDING), ("is_default", DESCENDING)])
    await db.documents.create_index([("user_id", ASCENDING), ("category", ASCENDING)])
    await db.skills.create_index([("user_id", ASCENDING), ("name", ASCENDING)])
    await db.projects.create_index([("user_id", ASCENDING)])
    await db.certifications.create_index([("user_id", ASCENDING)])
    await db.opportunities.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.applications.create_index([("user_id", ASCENDING), ("status", ASCENDING), ("deadline", ASCENDING)])
    await db.notifications.create_index([("user_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)])
    await db.conversations.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    await db.message_requests.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.integrations.create_index([("user_id", ASCENDING), ("provider", ASCENDING)], unique=True)
    await db.audit_logs.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.field_mappings.create_index([("normalized_label", ASCENDING)])
    await db.captured_messages.create_index([("user_id", ASCENDING), ("content_hash", ASCENDING)])
    await db.placement_inbox.create_index([("user_id", ASCENDING), ("dedup_key", ASCENDING)])
    await db.placement_inbox.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.extension_connections.create_index([("user_id", ASCENDING)], unique=True)
