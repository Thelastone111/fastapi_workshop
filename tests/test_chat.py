import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.main import app
from app.api.deps import get_session
from app.models import Base


# Фикстура тестового клиента и временной БД
@pytest.fixture()
def client():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    test_db_url = f"sqlite+aiosqlite:///{db_path}"

    test_engine = create_async_engine(test_db_url, echo=False)
    TestSessionLocal = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    async def init_models():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def override_get_session():
        async with TestSessionLocal() as session:
            yield session

    import asyncio
    asyncio.run(init_models())

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    asyncio.run(test_engine.dispose())
    if os.path.exists(db_path):
        os.remove(db_path)


# Фикстура авторизованного заголовка
@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    client.post("/auth/register", json={"username": "testuser", "password": "password123"})
    login_res = client.post("/auth/login", json={"username": "testuser", "password": "password123"})
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# Тест 1: создание сессии и приветствие бота
def test_create_session(client: TestClient, auth_headers: dict[str, str]):
    response = client.post("/chat/session", headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["id"] > 0
    assert "created_at" in data

    history_res = client.get(f"/chat/history/{data['id']}", headers=auth_headers)
    messages = history_res.json()
    assert len(messages) == 1
    assert messages[0]["sender"] == "bot"
    assert "поддержки" in messages[0]["text"]


# Тест 2: отправка сообщения и сохранение обоих сообщений
def test_send_message(client: TestClient, auth_headers: dict[str, str]):
    session_res = client.post("/chat/session", headers=auth_headers)
    session_id = session_res.json()["id"]

    msg_res = client.post(
        "/chat/message",
        headers=auth_headers,
        json={"session_id": session_id, "text": "Привет! Не запускается игра и падает FPS"},
    )
    assert msg_res.status_code == 200
    data = msg_res.json()

    assert data["user_message"]["sender"] == "user"
    assert data["user_message"]["text"] == "Привет! Не запускается игра и падает FPS"
    assert data["bot_message"]["sender"] == "bot"
    assert len(data["bot_message"]["text"]) > 0


# Тест 3: получение истории переписки и проверка доступа
def test_get_history(client: TestClient, auth_headers: dict[str, str]):
    session_res = client.post("/chat/session", headers=auth_headers)
    session_id = session_res.json()["id"]

    client.post(
        "/chat/message",
        headers=auth_headers,
        json={"session_id": session_id, "text": "Тикет 1024"},
    )

    history_res = client.get(f"/chat/history/{session_id}", headers=auth_headers)
    assert history_res.status_code == 200
    messages = history_res.json()
    assert len(messages) == 3
    assert messages[0]["sender"] == "bot"
    assert messages[1]["sender"] == "user"
    assert messages[2]["sender"] == "bot"
    assert "1024" in messages[2]["text"]

    not_found_res = client.get("/chat/history/9999", headers=auth_headers)
    assert not_found_res.status_code == 404


# Тест 4: валидация пустого сообщения
def test_empty_message_validation(client: TestClient, auth_headers: dict[str, str]):
    session_res = client.post("/chat/session", headers=auth_headers)
    session_id = session_res.json()["id"]

    bad_res = client.post(
        "/chat/message",
        headers=auth_headers,
        json={"session_id": session_id, "text": "   "},
    )
    assert bad_res.status_code == 422


# Тест 5: регистрация и вход, обработка ошибок авторизации
def test_auth_errors(client: TestClient):
    ok_res = client.post("/auth/register", json={"username": "support", "password": "secret123"})
    assert ok_res.status_code == 201

    dup_res = client.post("/auth/register", json={"username": "support", "password": "secret123"})
    assert dup_res.status_code == 400

    bad_login = client.post("/auth/login", json={"username": "support", "password": "wrongpass"})
    assert bad_login.status_code == 401

    short_res = client.post("/auth/register", json={"username": "ab", "password": "1"})
    assert short_res.status_code == 422


# Тест 6: очистка истории и приветствие новой сессии
def test_clear_history(client: TestClient, auth_headers: dict[str, str]):
    session_id = client.post("/chat/session", headers=auth_headers).json()["id"]
    client.post(
        "/chat/message",
        headers=auth_headers,
        json={"session_id": session_id, "text": "Привет, игра вылетает"},
    )

    clear_res = client.delete(f"/chat/history/{session_id}", headers=auth_headers)
    assert clear_res.status_code == 200
    assert client.get(f"/chat/history/{session_id}", headers=auth_headers).json() == []

    new_session_id = client.post("/chat/session", headers=auth_headers).json()["id"]
    new_history = client.get(f"/chat/history/{new_session_id}", headers=auth_headers).json()
    assert len(new_history) == 1
    assert new_history[0]["sender"] == "bot"


# Тест 7: запрет доступа к чужой сессии
def test_session_access_denied(client: TestClient, auth_headers: dict[str, str]):
    session_id = client.post("/chat/session", headers=auth_headers).json()["id"]

    client.post("/auth/register", json={"username": "intruder", "password": "secret123"})
    token = client.post(
        "/auth/login", json={"username": "intruder", "password": "secret123"}
    ).json()["access_token"]
    intruder_headers = {"Authorization": f"Bearer {token}"}

    assert client.get(f"/chat/history/{session_id}", headers=intruder_headers).status_code == 403
    write_res = client.post(
        "/chat/message",
        headers=intruder_headers,
        json={"session_id": session_id, "text": "чужое сообщение"},
    )
    assert write_res.status_code == 403
    assert client.get("/chat/history/9999", headers=auth_headers).status_code == 404


# Тест 8: ответы бота по темам техподдержки
def test_bot_support_topics(client: TestClient, auth_headers: dict[str, str]):
    session_id = client.post("/chat/session", headers=auth_headers).json()["id"]

    def bot_reply(text: str) -> str:
        response = client.post(
            "/chat/message",
            headers=auth_headers,
            json={"session_id": session_id, "text": text},
        )
        assert response.status_code == 200
        return response.json()["bot_message"]["text"]

    assert "блокировки" in bot_reply("забанили аккаунт")
    assert "никнейм" in bot_reply("жалоба на читера")
    assert "1024" in bot_reply("Тикет 1024")
    assert "не совсем понял" in bot_reply("погода сегодня хорошая")
