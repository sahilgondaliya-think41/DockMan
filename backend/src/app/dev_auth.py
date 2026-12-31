"""Development-only browser authentication adapter and test login routes."""

import secrets
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel

from app.auth import AUTH_COOKIE_NAME
from modules.core import AuthenticatedUser

DEV_TEST_USER = AuthenticatedUser(
    id=UUID("00000000-0000-4000-8000-000000000001"),
    email="browser-test@dockman.local",
)


class DevLoginRequest(BaseModel):
    token: str


class DevLoginResponse(BaseModel):
    authenticated: bool


class DevelopmentAuthenticationAdapter:
    def __init__(self, test_token: str) -> None:
        self._test_token = test_token

    def authenticate(self, token: str) -> AuthenticatedUser | None:
        if secrets.compare_digest(token, self._test_token):
            return DEV_TEST_USER
        return None


def create_dev_auth_router() -> APIRouter:
    router = APIRouter(prefix="/api/dev-auth", tags=["development authentication"])

    @router.post(
        "/login",
        response_model=DevLoginResponse,
        summary="Development browser login",
    )
    def dev_login(
        payload: DevLoginRequest,
        request: Request,
        response: Response,
    ) -> DevLoginResponse:
        if request.app.state.app_env != "development":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
        adapter: DevelopmentAuthenticationAdapter | None = getattr(
            request.app.state,
            "dev_auth_adapter",
            None,
        )
        user = adapter.authenticate(payload.token) if adapter else None
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid test token.",
            )
        response.set_cookie(
            key=AUTH_COOKIE_NAME,
            value=payload.token,
            httponly=True,
            secure=False,
            samesite="lax",
            path="/",
            max_age=3600,
        )
        return DevLoginResponse(authenticated=True)

    @router.post(
        "/logout",
        status_code=status.HTTP_204_NO_CONTENT,
        summary="Development browser logout",
    )
    def dev_logout(request: Request, response: Response) -> None:
        if request.app.state.app_env != "development":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
        response.delete_cookie(key=AUTH_COOKIE_NAME, path="/")

    return router
