"""v1 接口汇总。十个业务域在此聚合。"""

from fastapi import APIRouter

from app.api.v1 import (
    audit,
    auth,
    catalog,
    observability,
    org,
    overview,
    routing,
    security,
    support,
    system,
    traffic,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(overview.router)
api_router.include_router(catalog.router)
api_router.include_router(routing.router)
api_router.include_router(traffic.router)
api_router.include_router(observability.router)
api_router.include_router(security.router)
api_router.include_router(audit.router)
api_router.include_router(org.router)
api_router.include_router(system.router)
api_router.include_router(support.router)
