"""公开接口。

登录页在拿到令牌之前就要渲染品牌（Logo、主色、登录背景、页脚），因此这里
提供一个**只读、无鉴权、且只暴露展示字段**的公开接口。

与业务接口的边界：

- 只读，不接受任何写操作；
- 返回字段是白名单（`logo_url` / `favicon_url` / `primary_color` /
  `login_bg_url` / `footer_text`），`custom_css` / `custom_js` / `extra`
  这类可执行内容不对外；
- 路由挂在 `/public` 前缀下，与业务域路由物理分组，便于审计时区分。
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.models.org import Member, MemberRole, Organization, Role
from app.schemas.system import DemoAccountRead, PublicBrandRead
from app.services.system import BrandSettingService

public_router = APIRouter(prefix="/public", tags=["公开"])


@public_router.get(
    "/brand",
    response_model=ApiResponse[PublicBrandRead],
    summary="公开品牌配置（登录页用）",
)
async def get_public_brand(session: AsyncSession = Depends(get_db)):
    """返回登录页需要的品牌展示信息，无需登录。"""
    setting = await BrandSettingService(session).get_public()
    return ok(
        PublicBrandRead(
            logo_url=setting.logo_url,
            favicon_url=setting.favicon_url,
            primary_color=setting.primary_color,
            login_bg_url=setting.login_bg_url,
            footer_text=setting.footer_text,
        )
    )


@public_router.get(
    "/demo-accounts",
    response_model=ApiResponse[list[DemoAccountRead]],
    summary="演示账号（仅开发环境）",
)
async def list_demo_accounts(session: AsyncSession = Depends(get_db)):
    """列出可用于快速体验的成员账号。

    账号来自数据库里的真实成员（不含口令），登录页点一下即可填入用户名。
    生产环境不开放这个接口。
    """
    if settings.app_env == "production":
        raise NotFoundError("演示账号未在生产环境开放")

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one_or_none()
    if org is None:
        return ok([])

    stmt = (
        select(Member, Role.name)
        .join(MemberRole, MemberRole.member_id == Member.id)
        .join(Role, Role.id == MemberRole.role_id)
        .where(
            Member.organization_id == org.id,
            Member.status == "active",
            Member.is_deleted.is_(False),
        )
        .order_by(Member.created_at, Member.username)
        .limit(20)
    )
    rows = (await session.execute(stmt)).all()
    return ok(
        [
            DemoAccountRead(
                username=member.username,
                display_name=member.display_name,
                role_label=role_name,
            )
            for member, role_name in rows
        ][:8]
    )
