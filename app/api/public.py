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
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.system import PublicBrandRead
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
