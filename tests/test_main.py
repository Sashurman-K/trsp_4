import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from faker import Faker
from main import app, db

fake = Faker()

# Изоляция состояния: очистка словаря перед каждым тестом
@pytest.fixture(autouse=True)
def clear_db():
    db.clear()
    yield

@pytest_asyncio.fixture
async def async_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

@pytest.mark.asyncio
async def test_create_user(async_client: AsyncClient):
    payload = {"username": fake.user_name(), "age": fake.random_int(min=18, max=99)}
    response = await async_client.post("/users", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["username"] == payload["username"]
    assert data["age"] == payload["age"]

@pytest.mark.asyncio
async def test_get_existing_user(async_client: AsyncClient):
    payload = {"username": fake.user_name(), "age": fake.random_int(min=18, max=99)}
    create_resp = await async_client.post("/users", json=payload)
    user_id = create_resp.json()["id"]

    response = await async_client.get(f"/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == user_id

@pytest.mark.asyncio
async def test_get_nonexistent_user(async_client: AsyncClient):
    response = await async_client.get("/users/999")
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_delete_existing_user(async_client: AsyncClient):
    payload = {"username": fake.user_name(), "age": fake.random_int(min=18, max=99)}
    create_resp = await async_client.post("/users", json=payload)
    user_id = create_resp.json()["id"]

    delete_resp = await async_client.delete(f"/users/{user_id}")
    assert delete_resp.status_code == 204

@pytest.mark.asyncio
async def test_delete_user_twice(async_client: AsyncClient):
    payload = {"username": fake.user_name(), "age": fake.random_int(min=18, max=99)}
    create_resp = await async_client.post("/users", json=payload)
    user_id = create_resp.json()["id"]

    await async_client.delete(f"/users/{user_id}")
    delete_twice_resp = await async_client.delete(f"/users/{user_id}")
    assert delete_twice_resp.status_code == 404