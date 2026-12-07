from datetime import UTC, datetime

from app.core.crypto import encrypt, mask
from app.core.exceptions import BusinessError, NotFoundError
from app.models.audit import AuditLog, ChangeRequest
from app.models.catalog import ProviderCredential
from app.models.org import Plan
from app.models.routing import Route
from app.models.system import ApiKey
from app.models.traffic import Quota
from app.services.base import CrudService, transaction


class AuditLogService(CrudService[AuditLog]):
    """审计日志。只读查询。"""

    model = AuditLog
    search_fields = ("action", "resource_type", "resource_id")
    not_found_message = "审计日志不存在"

    async def record(
        self,
        *,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        actor_type: str = "member",
        actor_id: str | None = None,
        method: str | None = None,
        path: str | None = None,
        ip: str | None = None,
        user_agent: str | None = None,
        request_id: str | None = None,
        before: dict | None = None,
        after: dict | None = None,
        result: str = "success",
        error_message: str | None = None,
    ) -> AuditLog:
        return await self.repo.create(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            actor_type=actor_type,
            actor_id=actor_id,
            method=method,
            path=path,
            ip=ip,
            user_agent=user_agent,
            request_id=request_id,
            before=before,
            after=after,
            result=result,
            error_message=error_message,
        )


class ChangeRequestService(CrudService[ChangeRequest]):
    """变更申请与审批。

    流程：draft → pending → approved → applied → reverted（拒绝走 rejected）。
    `before_snapshot` / `after_snapshot` 记录变更内容，支撑回滚。
    """

    model = ChangeRequest
    search_fields = ("title", "change_type")
    not_found_message = "变更申请不存在"

    _TARGETS = {
        "route": Route,
        "quota": Quota,
        "apikey": ApiKey,
        "credential": ProviderCredential,
        "plan": Plan,
    }

    _FORBIDDEN_FIELDS = frozenset(
        {"id", "organization_id", "is_deleted", "created_at", "updated_at", "secret_cipher"}
    )

    _FORBIDDEN_FIELDS = frozenset(
        {"id", "organization_id", "is_deleted", "created_at", "updated_at", "secret_cipher"}
    )

    async def submit(self, data: dict, applicant_id: str) -> ChangeRequest:
        async with transaction(self.session):
            return await self.repo.create(**data, applicant_id=applicant_id, status="pending")

    async def approve(
        self, entity_id: str, approver_id: str, comment: str | None = None
    ) -> ChangeRequest:
        request = await self.get(entity_id)
        if request.status != "pending":
            raise BusinessError("仅待审批状态的申请可以审批")
        request.status = "approved"
        request.approver_id = approver_id
        if comment:
            request.reason = f"{request.reason or ''}\n审批意见：{comment}".strip()
        await self.session.commit()
        return request

    async def reject(
        self, entity_id: str, approver_id: str, comment: str | None = None
    ) -> ChangeRequest:
        request = await self.get(entity_id)
        if request.status != "pending":
            raise BusinessError("仅待审批状态的申请可以驳回")
        request.status = "rejected"
        request.approver_id = approver_id
        if comment:
            request.reason = f"{request.reason or ''}\n驳回意见：{comment}".strip()
        await self.session.commit()
        return request

    async def apply(self, entity_id: str) -> ChangeRequest:
        request = await self.get(entity_id)
        if request.status != "approved":
            raise BusinessError("仅已审批的申请可以执行")
        await self._write_snapshot(request, request.after_snapshot or {})
        request.status = "applied"
        request.applied_at = datetime.now(UTC)
        await self.session.commit()
        return request

    async def revert(self, entity_id: str) -> ChangeRequest:
        request = await self.get(entity_id)
        if request.status != "applied":
            raise BusinessError("仅已执行的申请可以回滚")
        await self._write_snapshot(request, request.before_snapshot or {})
        request.status = "reverted"
        request.reverted_at = datetime.now(UTC)
        await self.session.commit()
        return request

    async def _write_snapshot(self, request: ChangeRequest, snapshot: dict) -> None:
        if not snapshot:
            return
        model = self._TARGETS.get(request.change_type)
        if model is None or not request.resource_id:
            raise BusinessError("该变更类型不支持自动执行，请人工处理")
        target = await self.session.get(model, request.resource_id)
        if target is None:
            raise NotFoundError("变更目标不存在")
        fields = {
            key: value
            for key, value in snapshot.items()
            if key not in self._FORBIDDEN_FIELDS and hasattr(target, key)
        }
        # 凭证的密钥走加密通道，不能用快照里的明文直接覆盖密文字段
        if isinstance(target, ProviderCredential) and "secret" in snapshot:
            plain = snapshot["secret"]
            target.secret_cipher = encrypt(plain)
            target.key_prefix = mask(plain, 4)
            fields.pop("secret_cipher", None)
        for field, value in fields.items():
            setattr(target, field, value)
        await self.session.flush()
