"""Authentication endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from wuxia.api.dependencies import AuthSvc


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=10)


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


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, service: AuthSvc) -> AuthTokenResponse:
    tokens = await service.register(
        email=payload.email,
        username=payload.username,
        password=payload.password,
    )
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/login", response_model=AuthTokenResponse)
async def login(payload: LoginRequest, service: AuthSvc) -> AuthTokenResponse:
    tokens = await service.login(email=payload.email, password=payload.password)
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(payload: RefreshRequest, service: AuthSvc) -> AuthTokenResponse:
    tokens = await service.refresh(refresh_token=payload.refresh_token)
    return AuthTokenResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: RefreshRequest, service: AuthSvc) -> None:
    await service.logout(refresh_token=payload.refresh_token)
