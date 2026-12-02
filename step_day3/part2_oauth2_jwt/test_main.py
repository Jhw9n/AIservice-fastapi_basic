# 실습 2 자동 검증 — pytest -v
from datetime import timedelta

import jwt
from fastapi.testclient import TestClient

from config import ALGORITHM, SECRET_KEY
from main import app
from security import create_access_token

client = TestClient(app)


def token_of(u="johndoe", p="secret") -> str:
    return client.post("/token", data={"username": u, "password": p}).json()["access_token"]


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def test_login_returns_jwt():
    r = client.post("/token", data={"username": "johndoe", "password": "secret"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    payload = jwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["sub"] == "johndoe" and "exp" in payload


def test_login_wrong_password():
    r = client.post("/token", data={"username": "johndoe", "password": "wrong"})
    assert r.status_code == 401
    assert r.headers.get("www-authenticate") == "Bearer"


def test_me():
    r = client.get("/users/me/", headers=auth(token_of()))
    assert r.json() == {"username": "johndoe", "email": "johndoe@example.com",
                        "full_name": "John Doe", "disabled": False}


def test_items():
    assert client.get("/users/me/items/", headers=auth(token_of())).json() == [{"item_id": "Foo", "owner": "johndoe"}]


def test_inactive_user():
    r = client.get("/users/me/", headers=auth(token_of("alice", "secret2")))
    assert r.status_code == 400
    assert r.json() == {"detail": "Inactive user"}


def test_no_token():
    assert client.get("/users/me/").status_code == 401


def test_expired_token():
    t = create_access_token({"sub": "johndoe"}, timedelta(seconds=-1))
    r = client.get("/users/me/", headers=auth(t))
    assert r.status_code == 401
    assert r.json() == {"detail": "Could not validate credentials"}


def test_tampered_token():
    assert client.get("/users/me/", headers=auth(token_of() + "x")).status_code == 401


def test_token_without_sub():
    assert client.get("/users/me/", headers=auth(create_access_token({"user": "johndoe"}))).status_code == 401
