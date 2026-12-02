# 실습 1 자동 검증 — pytest -v
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def login(u, p):
    return client.post("/token", data={"username": u, "password": p})


def test_login_ok():
    assert login("johndoe", "secret").json() == {"access_token": "johndoe", "token_type": "bearer"}


def test_login_wrong_password():
    r = login("johndoe", "wrong")
    assert r.status_code == 400
    assert r.json() == {"detail": "Incorrect username or password"}


def test_me_without_token():
    r = client.get("/users/me")
    assert r.status_code == 401
    assert r.json() == {"detail": "Not authenticated"}


def test_me_ok_and_hash_hidden():
    r = client.get("/users/me", headers={"Authorization": "Bearer johndoe"})
    assert r.status_code == 200
    assert r.json() == {"username": "johndoe", "email": "johndoe@example.com",
                        "full_name": "John Doe", "disabled": False}
    assert "hashed_password" not in r.json()


def test_inactive_user():
    assert login("alice", "secret2").status_code == 200          # 로그인은 됨
    r = client.get("/users/me", headers={"Authorization": "Bearer alice"})
    assert r.status_code == 400
    assert r.json() == {"detail": "Inactive user"}


def test_unknown_token():
    r = client.get("/users/me", headers={"Authorization": "Bearer nobody"})
    assert r.status_code == 401
    assert r.headers.get("www-authenticate") == "Bearer"
