from pydantic import BaseModel, Field

from app.core.request_context import current_request_id


class ApiResponse[T](BaseModel):
    code: int = 0
    message: str = "ok"
    data: T | None = None
    request_id: str | None = None


class PageData[T](BaseModel):
    items: list[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20


def ok(data: object | None = None, message: str = "ok", code: int = 0) -> dict:
    """构造成功响应体。

    返回普通字典而非模型实例：FastAPI 会按 `response_model` 校验字典内容，
    若返回未参数化的 `ApiResponse` 实例，泛型模型校验会因类型不匹配而失败。
    """
    return {
        "code": code,
        "message": message,
        "data": data,
        "request_id": current_request_id() or None,
    }


def page_data(items: list[object], total: int, page: int, page_size: int) -> PageData:
    return PageData(items=items, total=total, page=page, page_size=page_size)
