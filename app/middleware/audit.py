"""审计留痕中间件。

所有业务写操作（POST / PUT / PATCH / DELETE）在成功后写一条审计日志。
审计使用独立会话，不受业务事务回滚影响——这正是审计要的语义：记录"发生过"。
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import get_db, session_factory
from app.services.audit import AuditLogService

logger = get_logger("app.audit")

WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
_VERBS = {"POST": "create", "PUT": "update", "PATCH": "update", "DELETE": "delete"}


class AuditTrailMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        if (
            request.method in WRITE_METHODS
            and response.status_code < 400
            and request.url.path.startswith(settings.api_prefix)
        ):
            await self._record(request)
        return response

    async def _record(self, request: Request) -> None:
        path = request.url.path
        parts = path[len(settings.api_prefix) :].strip("/").split("/")
        resource_type = parts[1] if len(parts) > 1 else (parts[0] if parts else "")
        resource_id = None
        if len(parts) > 2 and len(parts[2]) == 36:
            resource_id = parts[2]

        actor_id = getattr(request.state, "member_id", None)
        organization_id = getattr(request.state, "organization_id", None)
        action = f"{resource_type}.{_VERBS[request.method]}"

        try:
            async for session in self._sessions(request):
                service = AuditLogService(session, organization_id)
                await service.record(
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    actor_type="member" if actor_id else "anonymous",
                    actor_id=actor_id,
                    method=request.method,
                    path=path,
                    ip=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                    request_id=getattr(request.state, "request_id", None),
                    result="success",
                )
                await session.commit()
        except Exception:
            logger.exception("写入审计日志失败", extra={"path": path})

    async def _sessions(self, request: Request):
        """优先复用请求的会话依赖（测试可覆盖），否则开独立会话。"""
        override = request.app.dependency_overrides.get(get_db)
        if override is not None:
            async for session in override():
                yield session
            return
        async with session_factory() as session:
            yield session
