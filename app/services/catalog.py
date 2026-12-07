from datetime import UTC, datetime

from sqlalchemy import select

from app.core.crypto import decrypt, encrypt, mask
from app.core.exceptions import BusinessError, ConflictError
from app.models.catalog import (
    ModelEntry,
    Provider,
    ProviderCredential,
    VirtualModel,
)
from app.repositories.base import PublicScopedRepository
from app.services.base import CrudService, transaction


class ProviderService(CrudService[Provider]):
    """模型厂商。平台公共厂商对所有租户可见。"""

    model = Provider
    search_fields = ("name", "code", "provider_type")
    not_found_message = "模型厂商不存在"
    repo_class = PublicScopedRepository

    async def create_entity(self, data: dict) -> Provider:
        if await self.repo.exists(code=data["code"]):
            raise ConflictError("厂商编码已存在")
        async with transaction(self.session):
            return await self.repo.create(**data)


class ProviderCredentialService(CrudService[ProviderCredential]):
    """厂商凭证。密钥加密存储，仅返回脱敏前缀。"""

    model = ProviderCredential
    search_fields = ("name",)
    not_found_message = "厂商凭证不存在"

    async def create_entity(self, data: dict) -> ProviderCredential:
        secret: str = data.pop("secret")
        provider = await self.session.get(Provider, data["provider_id"])
        if provider is None:
            raise BusinessError("模型厂商不存在")
        data["secret_cipher"] = encrypt(secret)
        data["key_prefix"] = mask(secret, 4)
        async with transaction(self.session):
            return await self.repo.create(**data)

    async def update_entity(self, entity: ProviderCredential, data: dict) -> ProviderCredential:
        secret = data.pop("secret", None)
        if secret:
            entity.secret_cipher = encrypt(secret)
            entity.key_prefix = mask(secret, 4)
        async with transaction(self.session):
            return await self.repo.update(entity, **data)

    async def verify_credential(self, entity_id: str) -> dict[str, object]:
        """校验凭证密文可解密且配置完整。

        上游连通性由数据面在真实调用时验证，控制面只做凭证自身校验。
        """
        credential = await self.get(entity_id)
        try:
            plain = decrypt(credential.secret_cipher)
        except ValueError as exc:
            raise BusinessError(str(exc)) from exc
        credential.last_verified_at = datetime.now(UTC)
        await self.session.commit()
        return {
            "verified": bool(plain),
            "key_prefix": credential.key_prefix,
            "checked_at": credential.last_verified_at,
        }


class ModelService(CrudService[ModelEntry]):
    """模型目录。"""

    model = ModelEntry
    search_fields = ("model_code", "display_name")
    not_found_message = "模型不存在"
    repo_class = PublicScopedRepository

    async def create_entity(self, data: dict) -> ModelEntry:
        provider_id = data["provider_id"]
        model_code = data["model_code"]
        stmt = select(ModelEntry).where(
            ModelEntry.provider_id == provider_id, ModelEntry.model_code == model_code
        )
        existing = (await self.session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise ConflictError("该厂商下已存在同名模型")
        async with transaction(self.session):
            return await self.repo.create(**data)


class VirtualModelService(CrudService[VirtualModel]):
    """虚拟模型：网关对外的稳定服务契约。"""

    model = VirtualModel
    search_fields = ("code", "display_name")
    not_found_message = "虚拟模型不存在"

    async def create_entity(self, data: dict) -> VirtualModel:
        if await self.repo.exists(code=data["code"]):
            raise ConflictError("虚拟模型编码已存在")
        async with transaction(self.session):
            return await self.repo.create(**data)

    async def publish(self, entity_id: str) -> VirtualModel:
        virtual_model = await self.get(entity_id)
        if not virtual_model.default_route_id:
            raise BusinessError("虚拟模型必须绑定默认路由后才能发布")
        virtual_model.status = "published"
        virtual_model.published_at = datetime.now(UTC)
        await self.session.commit()
        return virtual_model
