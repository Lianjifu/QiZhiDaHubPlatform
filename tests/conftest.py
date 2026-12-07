import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.seed import (
    seed_organization,
    seed_permissions,
    seed_plan,
    seed_providers,
    seed_roles,
    seed_super_admin,
)
from app.db.session import get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db_session:
        permissions = await seed_permissions(db_session)
        roles = await seed_roles(db_session, permissions)
        org = await seed_organization(db_session)
        await seed_plan(db_session)
        await seed_providers(db_session)
        await seed_super_admin(db_session, roles, org)
        await db_session.commit()
        yield db_session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(session):
    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_credentials() -> dict[str, str]:
    from app.core.config import settings

    return {"username": "admin", "password": settings.super_admin_password}


@pytest_asyncio.fixture
async def auth_headers(client, admin_credentials) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
