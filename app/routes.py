from fastapi import APIRouter, HTTPException, Query, status
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
import logging

from models import PostCreate, PostUpdate, PostResponse, PostListResponse
from database import get_database

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Posts"])


def utcnow():
    return datetime.now(timezone.utc)


def serialize_post(doc: dict) -> dict:
    """Convert MongoDB document to API-friendly dict."""
    doc["_id"] = str(doc["_id"])
    return doc


# ─────────────────────────────── CREATE ────────────────────────────────
@router.post(
    "/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new post",
)
async def create_post(post: PostCreate):
    db = get_database()
    now = utcnow()
    doc = {
        **post.model_dump(),
        "created_at": now,
        "updated_at": now,
    }
    result = await db.posts.insert_one(doc)
    created = await db.posts.find_one({"_id": result.inserted_id})
    logger.info(f"Created post {result.inserted_id}")
    return serialize_post(created)


# ─────────────────────────────── READ ALL ──────────────────────────────
@router.get(
    "/posts",
    response_model=PostListResponse,
    summary="List all posts with pagination",
)
async def list_posts(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    published: bool | None = Query(None, description="Filter by published status"),
    author: str | None = Query(None, description="Filter by author"),
):
    db = get_database()
    query: dict = {}
    if published is not None:
        query["published"] = published
    if author:
        query["author"] = author

    skip = (page - 1) * page_size
    total = await db.posts.count_documents(query)
    cursor = db.posts.find(query).sort("created_at", -1).skip(skip).limit(page_size)
    posts = [serialize_post(doc) async for doc in cursor]
    return PostListResponse(posts=posts, total=total, page=page, page_size=page_size)


# ─────────────────────────────── READ ONE ──────────────────────────────
@router.get(
    "/posts/{post_id}",
    response_model=PostResponse,
    summary="Get a single post by ID",
)
async def get_post(post_id: str):
    db = get_database()
    try:
        oid = ObjectId(post_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid post ID format")

    doc = await db.posts.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail=f"Post {post_id} not found")
    return serialize_post(doc)


# ─────────────────────────────── UPDATE ────────────────────────────────
@router.put(
    "/posts/{post_id}",
    response_model=PostResponse,
    summary="Update an existing post",
)
async def update_post(post_id: str, post_update: PostUpdate):
    db = get_database()
    try:
        oid = ObjectId(post_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid post ID format")

    update_data = {k: v for k, v in post_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_data["updated_at"] = utcnow()
    result = await db.posts.update_one({"_id": oid}, {"$set": update_data})

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Post {post_id} not found")

    updated = await db.posts.find_one({"_id": oid})
    logger.info(f"Updated post {post_id}")
    return serialize_post(updated)


# ─────────────────────────────── DELETE ────────────────────────────────
@router.delete(
    "/posts/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post",
)
async def delete_post(post_id: str):
    db = get_database()
    try:
        oid = ObjectId(post_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid post ID format")

    result = await db.posts.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Post {post_id} not found")

    logger.info(f"Deleted post {post_id}")


# ─────────────────────────────── SEARCH ────────────────────────────────
@router.get(
    "/posts/search/",
    response_model=PostListResponse,
    summary="Full-text search across title and content",
)
async def search_posts(
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    db = get_database()
    query = {"$text": {"$search": q}}
    skip = (page - 1) * page_size
    total = await db.posts.count_documents(query)
    cursor = (
        db.posts.find(query, {"score": {"$meta": "textScore"}})
        .sort([("score", {"$meta": "textScore"})])
        .skip(skip)
        .limit(page_size)
    )
    posts = [serialize_post(doc) async for doc in cursor]
    return PostListResponse(posts=posts, total=total, page=page, page_size=page_size)
