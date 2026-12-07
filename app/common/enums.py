"""公共枚举：各业务实体的状态取值。

模型的 status 字段以字符串存储，取值范围由这里的枚举约束，
Schema 层用它们做入参校验，避免散落的魔法字符串。
"""

from enum import StrEnum


class StrEnumBase(StrEnum):
    def __str__(self) -> str:
        return self.value


class MemberStatus(StrEnumBase):
    ACTIVE = "active"
    DISABLED = "disabled"
    PENDING = "pending"


class OrgStatus(StrEnumBase):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CLOSED = "closed"


class ResourceStatus(StrEnumBase):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISABLED = "disabled"
    PENDING = "pending"
    ARCHIVED = "archived"


class AlertSeverity(StrEnumBase):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertStatus(StrEnumBase):
    OPEN = "open"
    ACKED = "acked"
    RESOLVED = "resolved"
    SILENCED = "silenced"


class ChangeRequestStatus(StrEnumBase):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    APPLIED = "applied"
    REVERTED = "reverted"


class VirtualModelStatus(StrEnumBase):
    DRAFT = "draft"
    PUBLISHED = "published"
    DISABLED = "disabled"


class RouteStrategy(StrEnumBase):
    WEIGHTED = "weighted"
    ROUND_ROBIN = "round_robin"
    FAILOVER = "failover"
    LEAST_COST = "least_cost"
    LOWEST_LATENCY = "lowest_latency"


class SubscriptionStatus(StrEnumBase):
    PENDING = "pending"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELED = "canceled"


class InvoiceStatus(StrEnumBase):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"
    VOID = "void"
    REFUNDED = "refunded"


class TicketStatus(StrEnumBase):
    OPEN = "open"
    PENDING = "pending"
    PROCESSING = "processing"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(StrEnumBase):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
