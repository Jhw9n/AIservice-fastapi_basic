# auth.py — 가짜 DB와 사용자 조회 · 가짜 해시
# ⚠️ 실습 1은 흐름 이해용입니다. "fakehashed" + 비밀번호는 진짜 해시가 아닙니다 (실습 2에서 bcrypt로 교체)
from schemas import UserInDB

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",      # 비밀번호: secret
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",     # 비밀번호: secret2
        "disabled": True,                          # 비활성 사용자
    },
}


def get_user(db: dict, username: str) -> UserInDB | None:
    if username in db:
        return UserInDB(**db[username])
    return None


def fake_hash_password(password: str) -> str:
    return "fakehashed" + password
