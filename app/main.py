import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.core.database import init_db, engine
from app.api.v1.router import api_v1_router
from app.api.web.views import web_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for setup and cleanup."""
    setup_logging()
    logger.info("Starting up %s v%s...", settings.APP_NAME, settings.APP_VERSION)
    
    # Ensure static and template directories exist
    os.makedirs(settings.STATIC_DIR, exist_ok=True)
    os.makedirs(os.path.join(settings.STATIC_DIR, "css"), exist_ok=True)
    os.makedirs(os.path.join(settings.STATIC_DIR, "js"), exist_ok=True)
    os.makedirs(settings.TEMPLATES_DIR, exist_ok=True)
    
    # Initialize DB schema
    await init_db()
    
    yield
    
    logger.info("Shutting down %s...", settings.APP_NAME)
    await engine.dispose()
    logger.info("Database connections closed.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Full-stack Async Podcast Aggregator & Streaming Platform",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS for potential separate frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
os.makedirs(settings.STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

# Include Routers
app.include_router(api_v1_router)
app.include_router(web_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
