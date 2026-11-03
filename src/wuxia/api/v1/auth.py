"""Authentication endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request, status
from pydantic import BaseModel, Field

from wuxia.api.dependencies import AuthSvc
from wuxia.application.auth_service import AuthRequestMetadata
from wuxia.core.api_errors import ApiError
from wuxia.core.security import hash_request_fingerprint


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=10)
    sect_name: str | None = Field(default=None, min_length=2, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


router = APIRouter(prefix="/auth", tags=["auth"])


def _request_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",", maxsplit=1)[0].strip()
    if request.client is not None and request.client.host:
        return request.client.host
    return "unknown"


def _build_auth_request_metadata(request: Request) -> AuthRequestMetadata:
    request_id = getattr(
        request.state, "request_id", request.headers.get("x-request-id", str(uuid.uuid4()))
    )
    ip_hash = hash_request_fingerprint(_request_ip(request), purpose="auth_ip")
    user_agent_hash = hash_request_fingerprint(
        request.headers.get("user-agent", "unknown"),
        purpose="auth_user_agent",
    )
    return AuthRequestMetadata(
        request_id=str(request_id),
        ip_hash=ip_hash,
        user_agent_hash=user_agent_hash,
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest, service: AuthSvc, request: Request
) -> AuthTokenResponse:
    metadata = _build_auth_request_metadata(request)
    try:
        tokens = await service.register(
            email=payload.email,
            username=payload.username,
            password=payload.password,
            sect_name=payload.sect_name,
            metadata=metadata,
        )
    except ApiError:
        await service.persist_security_side_effects()
        raise
    await service.persist_security_side_effects()
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/login", response_model=AuthTokenResponse)
async def login(payload: LoginRequest, service: AuthSvc, request: Request) -> AuthTokenResponse:
    metadata = _build_auth_request_metadata(request)
    try:
        tokens = await service.login(
            email=payload.email, password=payload.password, metadata=metadata
        )
    except ApiError:
        await service.persist_security_side_effects()
        raise
    await service.persist_security_side_effects()
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(payload: RefreshRequest, service: AuthSvc, request: Request) -> AuthTokenResponse:
    metadata = _build_auth_request_metadata(request)
    try:
        tokens = await service.refresh(refresh_token=payload.refresh_token, metadata=metadata)
    except ApiError:
        await service.persist_security_side_effects()
        raise
    await service.persist_security_side_effects()
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: RefreshRequest, service: AuthSvc, request: Request) -> None:
    metadata = _build_auth_request_metadata(request)
    try:
        await service.logout(refresh_token=payload.refresh_token, metadata=metadata)
    except ApiError:
        await service.persist_security_side_effects()
        raise
    await service.persist_security_side_effects()
