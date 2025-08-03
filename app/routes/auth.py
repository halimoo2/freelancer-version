"""
API routes for authentication and NDA access
Handles NDA code validation and session management
"""

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging
from typing import Optional

from app.models import NDAAuthRequest, NDAAuthResponse, ErrorResponse
from app.auth import AuthManager
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer(auto_error=False)

# Dependency injection
async def get_auth_manager():
    """Dependency to get auth manager instance."""
    return AuthManager(settings.secret_key, settings.nda_codes)


@router.post("/auth/nda", response_model=NDAAuthResponse)
async def authenticate_nda(
    auth_request: NDAAuthRequest,
    request: Request,
    response: Response,
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Authenticate with NDA code and receive access token.
    
    Rate-limited to prevent brute force attacks.
    """
    try:
        # Get client IP for rate limiting
        client_ip = auth_manager.get_client_ip(request)
        
        logger.info(f"NDA authentication attempt from {client_ip}")
        
        # Authenticate the NDA code
        auth_response = await auth_manager.authenticate_nda(auth_request, client_ip)
        
        # If successful, set HTTP-only cookie for additional security
        if auth_response.success and auth_response.token:
            response.set_cookie(
                key="nda_token",
                value=auth_response.token,
                httponly=True,
                secure=settings.is_production,  # HTTPS only in production
                samesite="strict",
                max_age=settings.jwt_expiration
            )
            
            logger.info(f"NDA authentication successful for {client_ip}")
        else:
            logger.warning(f"NDA authentication failed for {client_ip}: {auth_response.message}")
        
        return auth_response
        
    except HTTPException:
        # Re-raise HTTP exceptions (like rate limiting)
        raise
    except Exception as e:
        logger.error(f"Error during NDA authentication: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Authentication service temporarily unavailable"
            ).dict()
        )


@router.post("/auth/logout")
async def logout(
    request: Request,
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Logout and revoke current NDA session.
    """
    try:
        # Get token from header or cookie
        token = None
        if credentials:
            token = credentials.credentials
        else:
            token = auth_manager.extract_token_from_request(request)
        
        # Revoke token if provided
        revoked = False
        if token:
            revoked = auth_manager.revoke_token(token)
        
        # Clear cookie
        response.delete_cookie(
            key="nda_token",
            httponly=True,
            secure=settings.is_production,
            samesite="strict"
        )
        
        client_ip = auth_manager.get_client_ip(request)
        logger.info(f"Logout from {client_ip} - Token revoked: {revoked}")
        
        return {
            "success": True,
            "message": "Successfully logged out",
            "token_revoked": revoked
        }
        
    except Exception as e:
        logger.error(f"Error during logout: {e}")
        # Don't fail logout even if there's an error
        response.delete_cookie(key="nda_token")
        return {
            "success": True,
            "message": "Logged out (with errors)",
            "token_revoked": False
        }


@router.get("/auth/status")
async def get_auth_status(
    request: Request,
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Check current authentication status.
    """
    try:
        # Check if user is authenticated
        is_authenticated = auth_manager.is_nda_authenticated(request)
        
        # Get rate limit status
        client_ip = auth_manager.get_client_ip(request)
        rate_limit_status = auth_manager.get_rate_limit_status(client_ip)
        
        # Get token info if authenticated
        token_info = None
        if is_authenticated:
            token = auth_manager.extract_token_from_request(request)
            if token:
                payload = auth_manager.verify_jwt_token(token)
                if payload:
                    token_info = {
                        "expires_at": payload.get("exp"),
                        "issued_at": payload.get("iat"),
                        "type": payload.get("type")
                    }
        
        return {
            "authenticated": is_authenticated,
            "nda_access": is_authenticated,
            "token_info": token_info,
            "rate_limit": rate_limit_status,
            "client_ip": client_ip
        }
        
    except Exception as e:
        logger.error(f"Error getting auth status: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to get authentication status"
            ).dict()
        )


@router.get("/auth/rate-limit")
async def get_rate_limit_status(
    request: Request,
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Get current rate limiting status for the client.
    """
    try:
        client_ip = auth_manager.get_client_ip(request)
        rate_limit_status = auth_manager.get_rate_limit_status(client_ip)
        
        return {
            "client_ip": client_ip,
            "is_locked_out": rate_limit_status["is_locked_out"],
            "remaining_attempts": rate_limit_status["remaining_attempts"],
            "lockout_remaining_seconds": rate_limit_status["lockout_remaining"],
            "max_attempts": settings.rate_limit_attempts,
            "window_seconds": settings.rate_limit_window,
            "lockout_duration_seconds": settings.rate_limit_lockout
        }
        
    except Exception as e:
        logger.error(f"Error getting rate limit status: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to get rate limit status"
            ).dict()
        )


@router.post("/auth/verify-token")
async def verify_token(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Verify a JWT token's validity.
    """
    try:
        # Get token from header or cookie
        token = None
        if credentials:
            token = credentials.credentials
        else:
            token = auth_manager.extract_token_from_request(request)
        
        if not token:
            return {
                "valid": False,
                "error": "no_token",
                "message": "No token provided"
            }
        
        # Verify token
        payload = auth_manager.verify_jwt_token(token)
        
        if payload:
            return {
                "valid": True,
                "payload": {
                    "sub": payload.get("sub"),
                    "exp": payload.get("exp"),
                    "iat": payload.get("iat"),
                    "type": payload.get("type"),
                    "nda_authenticated": payload.get("nda_authenticated", False)
                }
            }
        else:
            return {
                "valid": False,
                "error": "invalid_token",
                "message": "Token is invalid or expired"
            }
        
    except Exception as e:
        logger.error(f"Error verifying token: {e}")
        return {
            "valid": False,
            "error": "verification_error",
            "message": "Token verification failed"
        }


# Admin endpoints (for development/debugging)
if settings.debug:
    
    @router.get("/auth/debug/sessions")
    async def debug_get_active_sessions(
        auth_manager: AuthManager = Depends(get_auth_manager)
    ):
        """
        Debug endpoint to view active sessions.
        Only available in debug mode.
        """
        return {
            "active_sessions": list(auth_manager.active_sessions),
            "session_count": len(auth_manager.active_sessions)
        }
    
    @router.post("/auth/debug/clear-rate-limits")
    async def debug_clear_rate_limits(
        auth_manager: AuthManager = Depends(get_auth_manager)
    ):
        """
        Debug endpoint to clear all rate limits.
        Only available in debug mode.
        """
        auth_manager.rate_limiter.attempts.clear()
        auth_manager.rate_limiter.lockouts.clear()
        
        return {
            "success": True,
            "message": "All rate limits cleared"
        }
