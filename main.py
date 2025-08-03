"""
Rantilini Portfolio Website - FastAPI Backend
Phase 5: Full-Stack Application with Secure NDA System

Main application entry point for the portfolio website backend.
Implements secure project data serving with NDA-gated access control.
"""

from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import uvicorn
import os
import logging
from pathlib import Path

# Import our modules
from app.models import ProjectEntry, AffiliateInstitution, NDAAuthRequest, NDAAuthResponse
from app.database import Database
from app.auth import AuthManager
from app.services import ProjectService, FilterService
from app.config import Settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize settings
settings = Settings()

# Global services
db = Database(settings.database_url)
auth_manager = AuthManager(settings.secret_key, settings.nda_codes)
project_service = ProjectService(db)
filter_service = FilterService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Rantilini Portfolio Backend...")
    await db.initialize()
    await project_service.load_initial_data()
    logger.info("Backend initialization complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Rantilini Portfolio Backend...")
    await db.close()


# Create FastAPI application
app = FastAPI(
    title="Rantilini Portfolio API",
    description="Secure backend for Rantilini's interactive portfolio website with NDA-gated content access",
    version="1.0.0",
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
    lifespan=lifespan
)

# Add security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=settings.allowed_hosts
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Import and include API routes
from app.routes import entries, auth, health

app.include_router(entries.router, prefix="/api", tags=["entries"])
app.include_router(auth.router, prefix="/api", tags=["authentication"])
app.include_router(health.router, prefix="/api", tags=["health"])

# Serve static files (CSS, JS, images)
static_path = Path("static")
if static_path.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve uploaded media files
media_path = Path("media")
if media_path.exists():
    app.mount("/media", StaticFiles(directory="media"), name="media")


@app.get("/", response_class=HTMLResponse)
async def serve_homepage():
    """Serve the main portfolio page."""
    try:
        return FileResponse("index.html")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Homepage not found")


@app.get("/favicon.ico")
async def serve_favicon():
    """Serve favicon."""
    try:
        return FileResponse("favicon.ico")
    except FileNotFoundError:
        # Return a 204 No Content if favicon doesn't exist
        return Response(status_code=204)


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    """Custom 404 handler that serves the main page for SPA routing."""
    if request.url.path.startswith("/api/"):
        # For API routes, return JSON error
        return HTTPException(status_code=404, detail="API endpoint not found")
    else:
        # For all other routes, serve the main page (SPA behavior)
        try:
            return FileResponse("index.html")
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Application not found")


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    """Global error handler for internal server errors."""
    logger.error(f"Internal server error on {request.url}: {str(exc)}")
    return HTTPException(
        status_code=500, 
        detail="Internal server error. Please try again later."
    )


# Add request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests for monitoring and debugging."""
    start_time = time.time()
    
    # Log request
    logger.info(f"{request.method} {request.url.path} - Client: {request.client.host}")
    
    response = await call_next(request)
    
    # Log response time
    process_time = time.time() - start_time
    logger.info(f"Response time: {process_time:.3f}s - Status: {response.status_code}")
    
    return response


if __name__ == "__main__":
    import time
    
    # Run the application
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
