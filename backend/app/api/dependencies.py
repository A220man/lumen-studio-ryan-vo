"""FastAPI dependencies shared across routers."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from ..core.config import settings
from ..core.database import Database, get_db

__all__ = ["get_db", "get_current_user", "CurrentUser", "require_admin", "require_viewer", "require_analyst"]


class CurrentUser:
    """Minimal user object — supports viewer/analyst/admin roles.

    In demo mode (local-only, binds 127.0.0.1) all endpoints are
    accessible as ``admin`` unless a more specific dependency is used.
    In production, OIDC token validation would set the role from claims.
    """

    def __init__(self, sub: str = "demo", role: str = "admin") -> None:
        self.sub = sub
        self.role = role
        self.preferred_username = sub

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_viewer(self) -> bool:
        return self.role == "viewer"

    @property
    def is_analyst(self) -> bool:
        return self.role == "analyst"


def get_current_user(request: Request) -> CurrentUser:
    """Resolve the authenticated user.

    In demo mode (local-only, binds 127.0.0.1) all endpoints are
    accessible as ``admin``.  In production, OIDC token validation
    would run here — not yet implemented (R1 milestone).
    """
    if settings.demo_mode:
        return CurrentUser()
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required (OIDC not configured)",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Dependency that requires the admin role."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return user


def require_viewer(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Dependency that requires the viewer role (or admin)."""
    if not user.is_viewer and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewer role required",
        )
    return user


def require_analyst(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Dependency that requires the analyst role (or admin)."""
    if not user.is_analyst and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Analyst role required",
        )
    return user
