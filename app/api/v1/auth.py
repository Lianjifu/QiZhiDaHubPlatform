from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
    TokenResponse,
)
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=ApiResponse[TokenResponse], summary="账号密码登录")
async def login(payload: LoginRequest, session: AsyncSession = Depends(get_db)):
    _member, tokens = await AuthService(session).login(payload.username, payload.password)
    return ok(TokenResponse(**tokens))


@router.post("/refresh", response_model=ApiResponse[TokenResponse], summary="刷新访问令牌")
async def refresh(payload: RefreshRequest, session: AsyncSession = Depends(get_db)):
    tokens = await AuthService(session).refresh(payload.refresh_token)
    return ok(TokenResponse(**tokens))


@router.post("/logout", response_model=ApiResponse[dict], summary="登出")
async def logout(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    await AuthService(session).logout(user.member)
    return ok({"message": "已登出"})


@router.get("/me", response_model=ApiResponse[MeResponse], summary="获取当前成员信息与权限")
async def me(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return ok(
        MeResponse(
            member=user.member,
            roles=list(user.roles),
            permissions=sorted(user.permissions),
            is_super_admin=user.is_super_admin,
        )
    )


@router.post("/change-password", response_model=ApiResponse[dict], summary="修改密码")
async def change_password(
    payload: ChangePasswordRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    await AuthService(session).change_password(
        user.member, payload.old_password, payload.new_password
    )
    return ok({"message": "密码已修改"})
