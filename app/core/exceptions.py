from typing import Any


class AppError(Exception):
    """业务异常基类。所有业务异常继承此类，由全局 handler 统一转换为响应体。"""

    code: int = 10000
    status_code: int = 400
    message: str = "操作失败"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: Any = None,
        code: int | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or type(self).message
        self.details = details
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.message)


class ValidationError(AppError):
    code = 10001
    status_code = 422
    message = "参数校验失败"


class BusinessError(AppError):
    code = 10002
    status_code = 400
    message = "业务规则不满足"


class UnauthorizedError(AppError):
    code = 49001
    status_code = 401
    message = "未认证或凭证已失效"


class PermissionDeniedError(AppError):
    code = 49002
    status_code = 403
    message = "无权访问该资源"


class NotFoundError(AppError):
    code = 10400
    status_code = 404
    message = "资源不存在"


class ConflictError(AppError):
    code = 10409
    status_code = 409
    message = "资源状态冲突"


class RateLimitError(AppError):
    code = 10429
    status_code = 429
    message = "请求过于频繁"


class ServiceUnavailableError(AppError):
    code = 10503
    status_code = 503
    message = "服务暂不可用"
