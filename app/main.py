from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from database import connect_to_mongo, close_mongo_connection
from routes import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — connecting to MongoDB...")
    await connect_to_mongo()
    yield
    logger.info("Shutting down — closing MongoDB connection...")
    await close_mongo_connection()


app = FastAPI(
    title="Posts API",
    description="Scalable CRUD API for Posts — deployed on Kubernetes",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "service": "posts-api"}


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Posts API is running",
        "docs": "/docs",
        "health": "/health",
    } 
