"""
API routes for health monitoring and system status
Essential for deployment monitoring and load balancer health checks
"""

from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
import time
import logging
import asyncio
from typing import Dict, Any

from app.models import HealthResponse, ErrorResponse
from app.database import Database
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Track application start time for uptime calculation
_start_time = time.time()


async def get_database():
    """Dependency to get database instance."""
    return Database(settings.database_url)


@router.get("/health", response_model=HealthResponse)
async def health_check(database: Database = Depends(get_database)):
    """
    Comprehensive health check endpoint.
    
    Required for Hugging Face Spaces monitoring and load balancer health checks.
    Returns 200 OK if all systems are operational.
    """
    try:
        # Calculate uptime
        uptime_seconds = time.time() - _start_time
        
        # Check database health
        database_status = "healthy"
        try:
            # Simple database connectivity test
            if not database.connection:
                await database.initialize()
            
            # Try a simple query
            count = await database.get_project_count(include_nda=False)
            if count >= 0:
                database_status = "healthy"
            else:
                database_status = "warning"
                
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            database_status = "unhealthy"
        
        # Check cache status (simplified)
        cache_status = "healthy"
        try:
            # Simple cache test
            test_key = "health_check_test"
            database._set_cache(test_key, "test_value")
            cached_value = database._get_cache(test_key)
            if cached_value == "test_value":
                cache_status = "healthy"
            else:
                cache_status = "warning"
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            cache_status = "unhealthy"
        
        # Determine overall status
        overall_status = "healthy"
        if database_status == "unhealthy" or cache_status == "unhealthy":
            overall_status = "unhealthy"
        elif database_status == "warning" or cache_status == "warning":
            overall_status = "warning"
        
        health_response = HealthResponse(
            status=overall_status,
            timestamp=datetime.utcnow(),
            version="1.0.0",
            uptime_seconds=uptime_seconds,
            database_status=database_status,
            cache_status=cache_status
        )
        
        # Return appropriate HTTP status code
        if overall_status == "unhealthy":
            raise HTTPException(status_code=503, detail=health_response.dict())
        elif overall_status == "warning":
            # Still return 200 but log the warning
            logger.warning(f"Health check warning: DB={database_status}, Cache={cache_status}")
        
        return health_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="health_check_failed",
                message="Health check service unavailable"
            ).dict()
        )


@router.get("/health/simple")
async def simple_health_check():
    """
    Simple health check that just returns OK.
    
    Useful for basic connectivity tests.
    """
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "rantilini-portfolio-api"
    }


@router.get("/health/detailed")
async def detailed_health_check(database: Database = Depends(get_database)):
    """
    Detailed health check with comprehensive system information.
    
    Provides extensive diagnostics for troubleshooting.
    """
    try:
        uptime_seconds = time.time() - _start_time
        
        # System information
        system_info = {
            "uptime_seconds": uptime_seconds,
            "uptime_human": _format_uptime(uptime_seconds),
            "version": "1.0.0",
            "environment": "production" if settings.is_production else "development",
            "debug_mode": settings.debug
        }
        
        # Database diagnostics
        database_info = await _get_database_diagnostics(database)
        
        # Cache diagnostics
        cache_info = _get_cache_diagnostics(database)
        
        # Configuration status
        config_info = {
            "cors_origins": len(settings.cors_origins),
            "allowed_hosts": len(settings.allowed_hosts),
            "rate_limiting_enabled": bool(settings.rate_limit_attempts),
            "nda_codes_configured": len(settings.nda_codes),
            "jwt_expiration_hours": settings.jwt_expiration // 3600
        }
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "system": system_info,
            "database": database_info,
            "cache": cache_info,
            "configuration": config_info
        }
        
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="detailed_health_check_failed",
                message="Detailed health check unavailable"
            ).dict()
        )


@router.get("/health/ready")
async def readiness_check(database: Database = Depends(get_database)):
    """
    Kubernetes-style readiness probe.
    
    Returns 200 when the service is ready to accept traffic.
    """
    try:
        # Check if database is ready
        if not database.connection:
            await database.initialize()
        
        # Try a simple database operation
        await database.get_project_count(include_nda=False)
        
        return {
            "ready": True,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail={
                "ready": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes-style liveness probe.
    
    Returns 200 when the service is alive (basic process health).
    """
    return {
        "alive": True,
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": time.time() - _start_time
    }


# Helper functions

async def _get_database_diagnostics(database: Database) -> Dict[str, Any]:
    """Get detailed database diagnostics."""
    try:
        if not database.connection:
            await database.initialize()
        
        # Get project counts
        total_projects = await database.get_project_count(include_nda=True)
        public_projects = await database.get_project_count(include_nda=False)
        nda_projects = total_projects - public_projects
        
        return {
            "status": "healthy",
            "connection": "active",
            "total_projects": total_projects,
            "public_projects": public_projects,
            "nda_projects": nda_projects,
            "database_file": database.db_path
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "connection": "failed"
        }


def _get_cache_diagnostics(database: Database) -> Dict[str, Any]:
    """Get cache diagnostics."""
    try:
        cache_size = len(database._cache)
        cache_timestamps = len(database.cache_timestamps)
        
        return {
            "status": "healthy",
            "cache_entries": cache_size,
            "timestamp_entries": cache_timestamps,
            "cache_ttl_seconds": database.cache_ttl
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


def _format_uptime(seconds: float) -> str:
    """Format uptime in human-readable format."""
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = int(seconds % 60)
    
    if days > 0:
        return f"{days}d {hours}h {minutes}m {seconds}s"
    elif hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"
