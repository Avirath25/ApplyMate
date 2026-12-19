from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_database
from app.core.security import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def list_notifications(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    items = []
    async for doc in db.notifications.find({"user_id": current_user["id"]}).sort("created_at", -1).limit(50):
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)
    unread_count = sum(1 for i in items if not i.get("is_read"))
    return {"items": items, "unread_count": unread_count}


@router.patch("/{notif_id}/read")
async def mark_notification_read(notif_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(notif_id):
        raise HTTPException(status_code=400, detail="Invalid notification ID")
    db = get_database()
    res = await db.notifications.find_one_and_update(
        {"_id": ObjectId(notif_id), "user_id": current_user["id"]},
        {"$set": {"is_read": True}},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Notification not found")
    res["id"] = str(res.pop("_id"))
    return res


@router.patch("/read-all")
async def mark_all_read(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_database()
    await db.notifications.update_many({"user_id": current_user["id"], "is_read": False}, {"$set": {"is_read": True}})
    return {"message": "All notifications marked as read."}


@router.delete("/{notif_id}")
async def delete_notification(notif_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if not ObjectId.is_valid(notif_id):
        raise HTTPException(status_code=400, detail="Invalid notification ID")
    db = get_database()
    res = await db.notifications.delete_one({"_id": ObjectId(notif_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Notification deleted"}
