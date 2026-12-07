from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "企智搭 · 管理中枢"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"

    database_url: str = "sqlite+aiosqlite:///./data/dahun.db"
    sql_echo: bool = False

    secret_key: str = "dev-only-secret-key-change-me-please-32bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"]
    )

    super_admin_email: str = "admin@qizhidai.com"
    super_admin_password: str = "Admin@123456"

    # 数据面（网关引擎）调用控制面内部接口的凭据
    internal_api_token: str = "change-me-internal-token"

    # 受变更管控的资源类型：这些资源的修改只能通过「变更申请 → 审批 → 执行」流程
    # 生效，直接调用 PUT 会被拒绝。留空数组可关闭管控。
    # 可选值：route / quota / credential / apikey
    change_approval_resources: list[str] = ["route", "quota", "credential", "apikey"]

    @model_validator(mode="after")
    def _check_secret(self) -> "Settings":
        if self.app_env == "production" and self.secret_key.startswith("dev-only-"):
            raise ValueError("生产环境必须配置 SECRET_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
