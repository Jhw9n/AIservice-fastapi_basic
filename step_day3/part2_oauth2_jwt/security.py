# security.py — 비밀번호 해시 · JWT 생성 (순수 함수만, FastAPI 의존성 없음)
from datetime import datetime, timedelta, timezone

import jwt                                   # PyJWT  (블로그: from jose import jwt)
from passlib.context import CryptContext

from config import ALGORITHM, SECRET_KEY

# bcrypt 방식 해시 (passlib 1.7.4 + bcrypt 4.0.1 조합 — 루트 requirements와 동일)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
