import sys
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure app package is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.core.task_manager import task_manager
from app.models import engine, Base

# Import API routers
from app.routers.predict import router as predict_router
from app.routers.progress import router as progress_router
from app.routers.result import router as result_router
from app.routers.chat import router as chat_router
from app.routers.health import router as health_router
from app.routers.implant import router as implant_router
from app.routers.auth_router import router as auth_router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="NiiView Segmentation API",
    description="Backend API for CBCT tooth segmentation using nnUNet",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Register routers
app.include_router(auth_router)
app.include_router(predict_router)
app.include_router(progress_router)
app.include_router(result_router)
app.include_router(chat_router)
app.include_router(health_router)
app.include_router(implant_router)


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down...")
    task_manager.stop()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,
        log_level=settings.LOG_LEVEL.lower()
    )
