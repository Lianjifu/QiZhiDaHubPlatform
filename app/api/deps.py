from dataclasses import dataclass, field

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PermissionDeniedError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.org import Member
from app.services.auth import AuthService


@dataclass(frozen=True)
class CurrentUser:
    """当前操作者上下文。"""

    member: Member
    permissions: frozenset[str] = field(default_factory=frozenset)
    roles: tuple[str, ...] = ()
    is_super_admin: bool = False

    @property
    def organization_id(self) -> str | None:
        return self.member.organization_id

    @property
    def member_id(self) -> str:
        return self.member.id

    def has(self, permission: str) -> bool:
        return self.is_super_admin or permission in self.permissions


async def get_current_user(
    request: Request, session: AsyncSession = Depends(get_db)
) -> CurrentUser:
    header = request.headers.get("Authorization")
    if not header or not header.startswith("Bearer "):
        raise UnauthorizedError("缺少访问令牌")

    payload = decode_token(header.removeprefix("Bearer ").strip())
    member_id = payload.get("sub")
    if not member_id:
        raise UnauthorizedError("凭证无效")

    member = await session.get(Member, member_id)
    if member is None or member.status != "active":
        raise UnauthorizedError("账号不可用")

    token_version = payload.get("tv")
    if token_version is not None and int(token_version) != member.token_version:
        raise UnauthorizedError("凭证已失效，请重新登录")

    auth_service = AuthService(session)
    permissions = frozenset(await auth_service.load_permissions(member.id))
    roles = tuple(role.code for role in await auth_service.load_roles(member.id))

    request.state.member_id = member.id
    request.state.organization_id = member.organization_id

    return CurrentUser(
        member=member,
        permissions=permissions,
        roles=roles,
        is_super_admin=member.is_super_admin,
    )


def require_permission(permission: str):
    """权限点校验依赖。平台超管绕过校验。"""

    async def checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not user.has(permission):
            raise PermissionDeniedError(f"缺少权限：{permission}")
        return user

    return checker
