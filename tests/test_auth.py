import os
import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import httpx
import jwt
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.constants import JWT_ALGORITHM


TEST_JWT_SECRET = "taskhub-auth-integration-test-key-only"


class AuthTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        database_url = os.getenv("TEST_DATABASE_URL")
        if not database_url:
            self.skipTest("Set TEST_DATABASE_URL to a migrated PostgreSQL test database")

        with patch.dict(os.environ, DATABASE_URL=database_url, JWT_SECRET_KEY=TEST_JWT_SECRET):
            from app.db.session import get_db
            from app.main import app

        engine = create_async_engine(database_url)
        self.addAsyncCleanup(engine.dispose)
        connection = await engine.connect()
        self.addAsyncCleanup(connection.close)
        transaction = await connection.begin()
        self.addAsyncCleanup(transaction.rollback)
        self.sessions = async_sessionmaker(
            connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )

        async def get_test_db():
            async with self.sessions() as session:
                yield session

        self.enterContext(patch.dict(app.dependency_overrides, {get_db: get_test_db}))
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        )
        self.addAsyncCleanup(self.client.aclose)
        self.user = {
            "username": f"test-{uuid4().hex}",
            "email": f"Test-{uuid4().hex}@example.org",
            "full_name": "Test User",
            "password": "  sample password  ",
        }

    async def register(self) -> int:
        response = await self.client.post("/api/users/register", json=self.user)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["email"], self.user["email"].lower())
        return response.json()["id"]

    async def login(self, password: str) -> httpx.Response:
        return await self.client.post(
            "/api/users/login", data={"username": self.user["username"], "password": password}
        )

    async def test_register_duplicate_username_and_case_variant_email(self) -> None:
        await self.register()
        for fields in (
            {"email": f"other-{uuid4().hex}@example.org"},
            {"username": f"other-{uuid4().hex}", "email": self.user["email"].swapcase()},
        ):
            with self.subTest(fields=fields):
                response = await self.client.post("/api/users/register", json={**self.user, **fields})
                self.assertEqual(response.status_code, 409, response.text)

    async def test_legacy_mixed_case_email_is_reserved(self) -> None:
        from app.models.user import User

        async with self.sessions() as session:
            session.add(User(
                username=f"legacy-{uuid4().hex}", email=self.user["email"],
                full_name="Legacy account", hashed_password="unused",
            ))
            await session.commit()

        response = await self.client.post("/api/users/register", json=self.user)
        self.assertEqual(response.status_code, 409, response.text)

    async def test_registration_validation_omits_credential_input(self) -> None:
        missing_email = {key: value for key, value in self.user.items() if key != "email"}
        for payload, field in (
            (missing_email, "email"),
            ({**self.user, "password": "short"}, "password"),
            ({**self.user, "password": "🙂" * 19}, "password"),
        ):
            with self.subTest(field=field):
                response = await self.client.post("/api/users/register", json=payload)
                self.assertEqual(response.status_code, 422, response.text)
                errors = response.json()["detail"]
                self.assertEqual(errors[0]["loc"], ["body", field])
                self.assertEqual(set(errors[0]), {"type", "loc", "msg"})
                self.assertNotIn(payload["password"], response.text)

    async def test_login_rejects_wrong_password(self) -> None:
        await self.register()
        response = await self.login("wrong password")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")

    async def test_login_rejects_inactive_user(self) -> None:
        from app.models.user import User

        user_id = await self.register()
        async with self.sessions() as session:
            user = await session.get(User, user_id)
            user.is_active = False
            await session.commit()

        response = await self.login(self.user["password"])
        self.assertEqual(response.status_code, 401)

    async def test_task_creation_checks_token_and_workspace_permissions(self) -> None:
        from app.models.project import Project
        from app.models.workspace import Workspace

        user_id = await self.register()
        login = await self.login(self.user["password"])
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        async with self.sessions() as session:
            workspace = Workspace(name="Auth tests", owner_id=user_id)
            session.add(workspace)
            await session.flush()
            project = Project(name="Auth tests", workspace_id=workspace.id)
            session.add(project)
            await session.commit()

        path = f"/api/projects/{project.id}/tasks"
        now = datetime.now(UTC)
        expired_token = jwt.encode(
            {"sub": str(user_id), "iat": now - timedelta(hours=1), "exp": now - timedelta(seconds=1)},
            TEST_JWT_SECRET,
            algorithm=JWT_ALGORITHM,
        )
        expired = await self.client.post(
            path, json={"title": "Test"}, headers={"Authorization": f"Bearer {expired_token}"}
        )
        self.assertEqual(expired.status_code, 401)
        self.assertEqual(expired.headers["WWW-Authenticate"], "Bearer")

        created = await self.client.post(
            path, json={"title": "Test"}, headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["created_by"], user_id)

        self.user["username"] = f"outsider-{uuid4().hex}"
        self.user["email"] = f"outsider-{uuid4().hex}@example.org"
        await self.register()
        outsider = await self.login(self.user["password"])
        self.assertEqual(outsider.status_code, 200, outsider.text)
        forbidden = await self.client.post(
            path, json={"title": "Test"},
            headers={"Authorization": f"Bearer {outsider.json()['access_token']}"},
        )
        self.assertEqual(forbidden.status_code, 403, forbidden.text)
