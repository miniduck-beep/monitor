from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import asyncio

from app.config import settings
from app.database import engine, Base, AsyncSessionLocal
from app.api import auth, monitors, subscriptions
from app.services.monitor_checker import check_all_monitors

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def monitor_check_task():
    """Background task for checking monitors"""
    while True:
        try:
            async with AsyncSessionLocal() as db:
                await check_all_monitors(db)
            await asyncio.sleep(60)  # Check every 60 seconds
        except Exception as e:
            logger.error(f"Monitor check error: {e}")
            await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("Starting Uptime Nexus API...")
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Database tables created")
    
    # Start background monitor checker
    task = asyncio.create_task(monitor_check_task())
    logger.info("Background monitor checker started")
    
    yield
    
    task.cancel()
    logger.info("Shutting down Uptime Nexus API...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(monitors.router, prefix="/api")
app.include_router(subscriptions.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
