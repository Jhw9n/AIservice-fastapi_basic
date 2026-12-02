# db.py — 가짜 사용자 DB (비밀번호는 bcrypt 해시로 저장)
from security import get_password_hash

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        # 비밀번호 "secret" — FastAPI 공식 문서와 같은 해시
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": get_password_hash("secret2"),   # 서버 시작 시 해시 생성
        "disabled": True,
    },
}
