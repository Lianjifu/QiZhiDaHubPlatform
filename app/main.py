"""应用装配：中间件、异常处理、路由注册、生命周期。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.internal import router as internal_router
from app.api.public import public_router
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging
from app.core.request_context import current_request_id
from app.db.session import engine
from app.middleware.access_log import AccessLogMiddleware
from app.middleware.audit import AuditTrailMiddleware
from app.middleware.request_id import RequestIDMiddleware

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("application started", extra={"env": settings.app_env})
    yield
    await engine.dispose()
    logger.info("application stopped")


app = FastAPI(
    title=settings.app_name,
    description="企智搭全家族的 AI 网关控制面与统一治理底座",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# 中间件注册顺序与执行顺序相反：最后注册的位于最外层
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuditTrailMiddleware)
app.add_middleware(AccessLogMiddleware)
app.add_middleware(RequestIDMiddleware)


def _envelope(code: int, message: str, data: object = None) -> dict:
    return {
        "code": code,
        "message": message,
        "data": data,
        "request_id": current_request_id() or None,
    }


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_envelope(exc.code, exc.message, exc.details),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_envelope(10001, "参数校验失败", {"errors": jsonable_encoder(exc.errors())}),
    )


@app.exception_handler(IntegrityError)
async def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    """唯一约束冲突归一为 409，避免把数据库异常暴露成 500。"""
    logger.warning("integrity error", extra={"path": request.url.path, "error": str(exc.orig)})
    return JSONResponse(status_code=409, content=_envelope(10409, "数据已存在，请检查唯一性字段"))


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error", extra={"path": request.url.path})
    return JSONResponse(status_code=500, content=_envelope(10000, "服务内部错误"))


app.include_router(api_router, prefix=settings.api_prefix)
app.include_router(public_router, prefix=settings.api_prefix)
app.include_router(internal_router)


@app.get("/health", tags=["运维"], summary="健康检查")
async def health() -> dict:
    return _envelope(0, "ok", {"status": "healthy", "app": settings.app_name})
