from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.org import Member, MemberRole, Permission, Role, RolePermission


class AuthService:
    """认证与成员上下文加载。"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _find_member(self, account: str) -> Member | None:
        stmt = select(Member).where((Member.username == account) | (Member.email == account))
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def authenticate(self, account: str, password: str) -> Member:
        member = await self._find_member(account)
        if member is None or not verify_password(password, member.password_hash):
            raise UnauthorizedError("用户名或密码错误")
        if member.status != "active":
            raise UnauthorizedError("账号已被禁用")
        return member

    async def issue_tokens(self, member: Member) -> dict[str, object]:
        access = create_access_token(
            member.id,
            organization_id=member.organization_id,
            extra={"tv": member.token_version},
        )
        refresh = create_refresh_token(
            member.id,
            organization_id=member.organization_id,
            extra={"tv": member.token_version},
        )
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": 60 * 60,
        }

    async def logout(self, member: Member) -> None:
        """登出：递增令牌版本，使此前签发的访问令牌立即失效。"""
        member.token_version += 1
        await self.session.commit()

    async def login(self, account: str, password: str) -> tuple[Member, dict[str, object]]:
        member = await self.authenticate(account, password)
        member.last_login_at = datetime.now(UTC)
        member.login_fail_count = 0
        await self.session.commit()
        return member, await self.issue_tokens(member)

    async def refresh(self, refresh_token: str) -> dict[str, object]:
        payload = decode_token(refresh_token, expected_type="refresh")
        member_id = payload.get("sub")
        if not member_id:
            raise UnauthorizedError("凭证无效")
        member = await self.session.get(Member, member_id)
        if member is None or member.status != "active":
            raise UnauthorizedError("账号不可用")
        # 登出与改密都会递增令牌版本，刷新令牌必须一并失效，
        # 否则旧的刷新令牌能在登出后换出新的访问令牌。
        token_version = payload.get("tv")
        if token_version is not None and int(token_version) != member.token_version:
            raise UnauthorizedError("凭证已失效，请重新登录")
        return await self.issue_tokens(member)

    async def load_roles(self, member_id: str) -> list[Role]:
        stmt = (
            select(Role)
            .join(MemberRole, MemberRole.role_id == Role.id)
            .where(MemberRole.member_id == member_id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def load_permissions(self, member_id: str) -> list[str]:
        stmt = (
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(MemberRole, MemberRole.role_id == RolePermission.role_id)
            .where(MemberRole.member_id == member_id)
            .distinct()
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def change_password(self, member: Member, old_password: str, new_password: str) -> None:
        if not verify_password(old_password, member.password_hash):
            raise UnauthorizedError("原密码不正确")
        member.password_hash = hash_password(new_password)
        # 改密后旧令牌立即失效
        member.token_version += 1
        await self.session.commit()
