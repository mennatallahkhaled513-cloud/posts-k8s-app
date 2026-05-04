import os
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure

logger = logging.getLogger(__name__)

# Loaded from environment / Kubernetes ConfigMap + Secret
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://mongo-0.mongo-service:27017,mongo-1.mongo-service:27017,mongo-2.mongo-service:27017/?replicaSet=rs0",
)
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "postsdb")

client: AsyncIOMotorClient = None
db = None


async def connect_to_mongo():
    global client, db
    logger.info(f"Connecting to MongoDB at: {MONGO_URI}")
    client = AsyncIOMotorClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=10000,
        socketTimeoutMS=10000,
    )
    db = client[MONGO_DB_NAME]

    # Verify connection
    await client.admin.command("ping")
    logger.info("Successfully connected to MongoDB replica set")

    # Create indexes
    await db.posts.create_index("title")
    await db.posts.create_index("author")
    await db.posts.create_index("created_at")
    await db.posts.create_index([("title", "text"), ("content", "text")])
    logger.info("Database indexes created")


async def close_mongo_connection():
    global client
    if client:
        client.close()
        logger.info("MongoDB connection closed")


def get_database():
    return db
