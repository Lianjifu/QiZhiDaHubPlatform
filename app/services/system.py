import hashlib
import secrets
from datetime import UTC, datetime

from app.core.exceptions import BusinessError
from app.core.pagination import PageParams
from app.models.system import AlertRule, ApiKey, BrandSetting, NotifyChannel
from app.services.base import CrudService, transaction

KEY_PREFIX = "dh_"


def _hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _single_page() -> PageParams:
    return PageParams(page=1, page_size=1)


def _pick_brand(entities: list[BrandSetting]) -> BrandSetting:
    """品牌配置取平台级那条（`organization_id` 为空），没有就退回第一条。"""
    platform = [e for e in entities if e.organization_id is None]
    return platform[0] if platform else entities[0]


class BrandSettingService(CrudService[BrandSetting]):
    """品牌与界面定制。组织级单例。"""

    model = BrandSetting
    search_fields = ()
    not_found_message = "品牌配置不存在"

    async def get_current(self) -> BrandSetting:
        entities, _ = await self.repo.list(_single_page())
        if entities:
            return _pick_brand(entities)
        async with transaction(self.session):
            return await self.repo.create()

    async def get_public(self) -> BrandSetting:
        """平台级品牌配置。

        登录页未认证时也要显示品牌，取平台级（`organization_id` 为空）的那条；
        没有平台级记录时退回任意一条，保证登录页总能渲染出默认品牌。
        """
        entities, _ = await self.repo.list(PageParams(page=1, page_size=50))
        if not entities:
            async with transaction(self.session):
                entities = [await self.repo.create()]
        return _pick_brand(entities)

    async def update_current(self, data: dict) -> BrandSetting:
        setting = await self.get_current()
        async with transaction(self.session):
            return await self.repo.update(setting, **data)


class NotifyChannelService(CrudService[NotifyChannel]):
    """通知与告警渠道。"""

    model = NotifyChannel
    search_fields = ("name",)
    not_found_message = "通知渠道不存在"

    async def test_channel(self, entity_id: str) -> dict[str, object]:
        """标记一次连通性测试。

        实际投递由通知模块实现，本接口只登记测试时间与配置有效性。
        """
        channel = await self.get(entity_id)
        if not channel.config:
            raise BusinessError("渠道尚未配置参数，无法测试")
        channel.last_test_at = datetime.now(UTC)
        await self.session.commit()
        return {
            "channel_id": channel.id,
            "channel_type": channel.channel_type,
            "tested_at": channel.last_test_at,
            "config_valid": True,
        }


class AlertRuleService(CrudService[AlertRule]):
    """异常告警规则。"""

    model = AlertRule
    search_fields = ("name", "metric")
    not_found_message = "告警规则不存在"


class ApiKeyService(CrudService[ApiKey]):
    """开放平台密钥。明文只在创建与轮换时返回一次。"""

    model = ApiKey
    search_fields = ("name", "key_prefix")
    not_found_message = "密钥不存在"

    async def create_key(self, data: dict, created_by: str | None = None) -> tuple[ApiKey, str]:
        raw_key = KEY_PREFIX + secrets.token_urlsafe(32)
        async with transaction(self.session):
            entity = await self.repo.create(
                **data,
                key_prefix=raw_key[:11],
                key_hash=_hash_key(raw_key),
                created_by=created_by,
                status="active",
            )
        return entity, raw_key

    async def rotate_key(self, entity_id: str) -> tuple[ApiKey, str]:
        entity = await self.get(entity_id)
        raw_key = KEY_PREFIX + secrets.token_urlsafe(32)
        entity.key_prefix = raw_key[:11]
        entity.key_hash = _hash_key(raw_key)
        entity.status = "active"
        await self.session.commit()
        return entity, raw_key

    async def revoke(self, entity_id: str) -> ApiKey:
        entity = await self.get(entity_id)
        entity.status = "revoked"
        await self.session.commit()
        return entity
