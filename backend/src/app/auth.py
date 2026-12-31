"""Resolve the authenticated user required by HTTP endpoints."""

from fastapi import Cookie, HTTPException, Request, status

from modules.core import AuthenticatedUser, AuthenticationPort

AUTH_COOKIE_NAME = "dockman_session"


def require_authenticated_user(
    request: Request,
    session_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
) -> AuthenticatedUser:
    authentication: AuthenticationPort | None = getattr(
        request.app.state,
        "authentication_port",
        None,
    )
    user = authentication.authenticate(session_token) if authentication and session_token else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
