"""ORM 模型统一导出。

Alembic 的 env.py 通过 `from app.models import Base` 触发全部模型注册，
因此本文件必须导入所有域的模型。
"""

from app.db.base import Base
from app.models.audit import AuditLog, ChangeRequest
from app.models.catalog import ModelEntry, Provider, ProviderCredential, VirtualModel
from app.models.observability import CostRecord, RequestLog, UsageRecord
from app.models.org import (
    Department,
    Invoice,
    Member,
    MemberRole,
    Organization,
    Permission,
    Plan,
    Role,
    RolePermission,
    Subscription,
)
from app.models.overview import Alert
from app.models.routing import FallbackPolicy, GrayRelease, Route
from app.models.security import ContentReview, DataPolicy, GuardrailRule, RiskReport
from app.models.support import Announcement, Notification, Ticket
from app.models.system import AlertRule, ApiKey, BrandSetting, NotifyChannel
from app.models.traffic import CachePolicy, GatewayInstance, Quota, RateLimitRule

__all__ = [
    "Base",
    "Alert",
    "Provider",
    "ProviderCredential",
    "ModelEntry",
    "VirtualModel",
    "Route",
    "FallbackPolicy",
    "GrayRelease",
    "RateLimitRule",
    "Quota",
    "CachePolicy",
    "GatewayInstance",
    "RequestLog",
    "UsageRecord",
    "CostRecord",
    "GuardrailRule",
    "ContentReview",
    "DataPolicy",
    "RiskReport",
    "AuditLog",
    "ChangeRequest",
    "Organization",
    "Department",
    "Member",
    "Role",
    "Permission",
    "RolePermission",
    "MemberRole",
    "Plan",
    "Subscription",
    "Invoice",
    "BrandSetting",
    "NotifyChannel",
    "AlertRule",
    "ApiKey",
    "Announcement",
    "Notification",
    "Ticket",
]
