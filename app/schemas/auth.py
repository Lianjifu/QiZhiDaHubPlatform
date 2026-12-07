from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64, description="用户名或邮箱")
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="access token 有效秒数")


class MemberBrief(ORMBase):
    id: str
    username: str
    display_name: str
    email: str
    organization_id: str | None = None
    avatar_url: str | None = None


class MeResponse(BaseModel):
    member: MemberBrief
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    is_super_admin: bool = False


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
