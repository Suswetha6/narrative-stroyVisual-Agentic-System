"""MongoDB access helpers."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorClient

from models import Story, StorySummary, TraceEvent


_mongo_url = os.environ["MONGO_URL"]
_db_name = os.environ["DB_NAME"]

client = AsyncIOMotorClient(_mongo_url)
db = client[_db_name]

stories_col = db["stories"]
traces_col = db["traces"]


def _serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively convert datetime to ISO string for Mongo storage."""
    if isinstance(doc, dict):
        return {k: _serialize(v) for k, v in doc.items()}
    if isinstance(doc, list):
        return [_serialize(v) for v in doc]
    if isinstance(doc, datetime):
        return doc.isoformat()
    return doc


def _deserialize(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively convert ISO datetime strings back to datetime objects."""
    if not isinstance(doc, dict):
        return doc
    out: Dict[str, Any] = {}
    for k, v in doc.items():
        if isinstance(v, str) and len(v) >= 19 and v[4] == "-" and v[10] == "T":
            try:
                out[k] = datetime.fromisoformat(v)
                continue
            except ValueError:
                pass
        if isinstance(v, dict):
            out[k] = _deserialize(v)
        elif isinstance(v, list):
            out[k] = [_deserialize(x) if isinstance(x, dict) else x for x in v]
        else:
            out[k] = v
    return out


async def save_story(story: Story) -> None:
    story.updated_at = datetime.now(timezone.utc)
    doc = _serialize(story.model_dump())
    await stories_col.update_one(
        {"id": story.id}, {"$set": doc}, upsert=True
    )


async def get_story(story_id: str) -> Optional[Story]:
    doc = await stories_col.find_one({"id": story_id}, {"_id": 0})
    if not doc:
        return None
    return Story(**_deserialize(doc))


async def list_stories(limit: int = 50) -> List[StorySummary]:
    cursor = stories_col.find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
    out: List[StorySummary] = []
    async for doc in cursor:
        doc = _deserialize(doc)
        thumb = None
        scene_assets = doc.get("scene_assets") or []
        if scene_assets:
            thumb = scene_assets[0].get("image_path")
        out.append(StorySummary(
            id=doc["id"],
            title=doc.get("title", "Untitled"),
            status=doc.get("status", "pending"),
            created_at=doc["created_at"],
            thumbnail=thumb,
            seed_id=doc.get("seed_id"),
        ))
    return out


async def add_trace(event: TraceEvent) -> None:
    doc = _serialize(event.model_dump())
    await traces_col.insert_one(doc)


async def list_traces(story_id: str) -> List[TraceEvent]:
    cursor = traces_col.find({"story_id": story_id}, {"_id": 0}).sort("timestamp", 1)
    out: List[TraceEvent] = []
    async for doc in cursor:
        out.append(TraceEvent(**_deserialize(doc)))
    return out
