"""
Authentication and authorization system for the Rantilini Portfolio Backend
Handles NDA code validation, JWT token management, and session security
"""

import bcrypt
import jwt
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Optional, Set
from collections import defaultdict
import time
import logging
from fastapi import HTTPException, Request
from app.models import NDAAuthRequest, NDAAuthResponse

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter for NDA authentication attempts."""
    
    def __init__(self, max_attempts: int = 5, window_seconds: int = 300, lockout_seconds: int = 900):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.lockout_seconds = lockout_seconds
        self.attempts: Dict[str, list] = defaultdict(list)
        self.lockouts: Dict[str, float] = {}
        
    def is_locked_out(self, ip_address: str) -> bool:
        """Check if an IP address is currently locked out."""
        if ip_address in self.lockouts:
            if time.time() - self.lockouts[ip_address] < self.lockout_seconds:
                return True
            else:
                # Lockout expired, remove it
                del self.lockouts[ip_address]
        return False
    
    def can_attempt(self, ip_address: str) -> bool:
        """Check if an IP address can make an attempt."""
        if self.is_locked_out(ip_address):
            return False
        
        # Clean old attempts
        current_time = time.time()
        self.attempts[ip_address] = [
            attempt_time for attempt_time in self.attempts[ip_address]
            if current_time - attempt_time < self.window_seconds
        ]
        
        return len(self.attempts[ip_address]) < self.max_attempts
    
    def record_attempt(self, ip_address: str, success: bool = False):
        """Record an authentication attempt."""
        current_time = time.time()
        
        if not success:
            self.attempts[ip_address].append(current_time)
            
            # Check if we should lockout this IP
            if len(self.attempts[ip_address]) >= self.max_attempts:
                self.lockouts[ip_address] = current_time
                logger.warning(f"IP {ip_address} locked out due to too many failed attempts")
        else:
            # Clear attempts on successful authentication
            if ip_address in self.attempts:
                del self.attempts[ip_address]
            if ip_address in self.lockouts:
                del self.lockouts[ip_address]
    
    def get_remaining_attempts(self, ip_address: str) -> int:
        """Get remaining attempts for an IP address."""
        if self.is_locked_out(ip_address):
            return 0
        
        current_time = time.time()
        self.attempts[ip_address] = [
            attempt_time for attempt_time in self.attempts[ip_address]
            if current_time - attempt_time < self.window_seconds
        ]
        
        return max(0, self.max_attempts - len(self.attempts[ip_address]))
    
    def get_lockout_remaining(self, ip_address: str) -> int:
        """Get remaining lockout time in seconds."""
        if not self.is_locked_out(ip_address):
            return 0
        
        lockout_time = self.lockouts.get(ip_address, 0)
        elapsed = time.time() - lockout_time
        return max(0, int(self.lockout_seconds - elapsed))


class AuthManager:
    """Authentication manager for NDA access control."""
    
    def __init__(self, secret_key: str, nda_codes: Dict[str, str], 
                 rate_limit_config: Optional[Dict] = None):
        self.secret_key = secret_key
        self.nda_codes = nda_codes  # Map of plain codes to bcrypt hashes
        self.jwt_algorithm = "HS256"
        self.jwt_expiration_hours = 24
        
        # Initialize rate limiter
        rate_config = rate_limit_config or {}
        self.rate_limiter = RateLimiter(
            max_attempts=rate_config.get('max_attempts', 5),
            window_seconds=rate_config.get('window_seconds', 300),
            lockout_seconds=rate_config.get('lockout_seconds', 900)
        )
        
        # Active sessions tracking
        self.active_sessions: Set[str] = set()
        
        logger.info(f"AuthManager initialized with {len(self.nda_codes)} NDA codes")
    
    def hash_nda_code(self, code: str) -> str:
        """Hash an NDA code using bcrypt."""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(code.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def verify_nda_code(self, code: str, hashed_code: str) -> bool:
        """Verify an NDA code against its hash."""
        try:
            return bcrypt.checkpw(code.encode('utf-8'), hashed_code.encode('utf-8'))
        except Exception as e:
            logger.error(f"Error verifying NDA code: {e}")
            return False
    
    def is_valid_nda_code(self, code: str) -> bool:
        """Check if an NDA code is valid."""
        if not code or not code.strip():
            return False
        
        code = code.strip()
        
        # Check against all stored hashed codes
        for stored_hash in self.nda_codes.values():
            if self.verify_nda_code(code, stored_hash):
                return True
        
        return False
    
    def create_jwt_token(self, data: Dict) -> str:
        """Create a JWT token with expiration."""
        payload = {
            **data,
            "exp": datetime.utcnow() + timedelta(hours=self.jwt_expiration_hours),
            "iat": datetime.utcnow(),
            "type": "nda_access"
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.jwt_algorithm)
    
    def verify_jwt_token(self, token: str) -> Optional[Dict]:
        """Verify and decode a JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.jwt_algorithm])
            
            # Check if token is still active
            if payload.get("jti") not in self.active_sessions:
                return None
            
            return payload
        except jwt.ExpiredSignatureError:
            logger.info("JWT token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid JWT token: {e}")
            return None
    
    def revoke_token(self, token: str) -> bool:
        """Revoke a JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.jwt_algorithm])
            jti = payload.get("jti")
            if jti and jti in self.active_sessions:
                self.active_sessions.remove(jti)
                return True
        except jwt.InvalidTokenError:
            pass
        return False
    
    async def authenticate_nda(self, request: NDAAuthRequest, ip_address: str) -> NDAAuthResponse:
        """Authenticate an NDA code and return a JWT token."""
        
        # Check rate limiting
        if not self.rate_limiter.can_attempt(ip_address):
            lockout_remaining = self.rate_limiter.get_lockout_remaining(ip_address)
            if lockout_remaining > 0:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "too_many_attempts",
                        "message": f"Too many failed attempts. Try again in {lockout_remaining} seconds.",
                        "lockout_remaining": lockout_remaining
                    }
                )
            else:
                remaining = self.rate_limiter.get_remaining_attempts(ip_address)
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "rate_limited",
                        "message": f"Rate limited. {remaining} attempts remaining.",
                        "attempts_remaining": remaining
                    }
                )
        
        # Validate the NDA code
        is_valid = self.is_valid_nda_code(request.code)
        
        # Record the attempt
        self.rate_limiter.record_attempt(ip_address, success=is_valid)
        
        if not is_valid:
            remaining = self.rate_limiter.get_remaining_attempts(ip_address)
            logger.warning(f"Invalid NDA code attempt from {ip_address}")
            
            return NDAAuthResponse(
                success=False,
                message=f"Invalid NDA code. {remaining} attempts remaining."
            )
        
        # Generate JWT token
        import uuid
        jti = str(uuid.uuid4())
        token_data = {
            "sub": "nda_access",
            "jti": jti,
            "ip": ip_address,
            "nda_authenticated": True
        }
        
        token = self.create_jwt_token(token_data)
        expires_at = datetime.utcnow() + timedelta(hours=self.jwt_expiration_hours)
        
        # Track active session
        self.active_sessions.add(jti)
        
        logger.info(f"NDA authentication successful for IP {ip_address}")
        
        return NDAAuthResponse(
            success=True,
            message="NDA authentication successful",
            token=token,
            expires_at=expires_at
        )
    
    def extract_token_from_request(self, request: Request) -> Optional[str]:
        """Extract JWT token from request headers or cookies."""
        # Check Authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]
        
        # Check cookies
        token = request.cookies.get("nda_token")
        if token:
            return token
        
        return None
    
    def is_nda_authenticated(self, request: Request) -> bool:
        """Check if the request has valid NDA authentication."""
        token = self.extract_token_from_request(request)
        if not token:
            return False
        
        payload = self.verify_jwt_token(token)
        return payload is not None and payload.get("nda_authenticated", False)
    
    def get_client_ip(self, request: Request) -> str:
        """Get client IP address from request."""
        # Check for forwarded headers (common in production)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if hasattr(request, 'client') and request.client:
            return request.client.host
        
        return "unknown"
    
    async def cleanup_expired_sessions(self):
        """Clean up expired sessions (should be run periodically)."""
        # This is a simplified cleanup - in production you might want to store
        # session metadata in a database for more sophisticated cleanup
        pass
    
    def get_rate_limit_status(self, ip_address: str) -> Dict:
        """Get rate limit status for an IP address."""
        return {
            "is_locked_out": self.rate_limiter.is_locked_out(ip_address),
            "remaining_attempts": self.rate_limiter.get_remaining_attempts(ip_address),
            "lockout_remaining": self.rate_limiter.get_lockout_remaining(ip_address)
        }


# Utility functions for generating secure NDA codes

def generate_nda_codes(codes: List[str]) -> Dict[str, str]:
    """Generate bcrypt hashes for a list of NDA codes."""
    auth_manager = AuthManager("dummy", {})
    return {code: auth_manager.hash_nda_code(code) for code in codes}


if __name__ == "__main__":
    # Utility script to generate hashed NDA codes
    import sys
    
    if len(sys.argv) > 1:
        codes = sys.argv[1:]
        hashed_codes = generate_nda_codes(codes)
        
        print("Generated NDA code hashes:")
        for code, hash_value in hashed_codes.items():
            print(f'"{code}": "{hash_value}"')
    else:
        print("Usage: python auth.py <code1> <code2> ...")
        print("Example: python auth.py 123456 secret789")
