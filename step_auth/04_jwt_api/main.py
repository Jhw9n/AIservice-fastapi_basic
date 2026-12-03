# =====================================================================
#  [인증 04] JWT 로그인 API — OAuth2 Bearer 표준 방식  
# =====================================================================
#  📌 사용자 : alice / password (user) · admin / admin1234 (admin)
#  📚 TODO 1 → 6 순서로 작성
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ Swagger : /docs → [Authorize] → alice / password → /me 실행
#  ✅ 채점 : pytest -v        (11개 모두 PASSED)
# =====================================================================
import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt import ExpiredSignatureError, InvalidTokenError

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-secret-key-change-me-0123456789")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

app = FastAPI(title="인증 04 - JWT")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")   # Authorization: Bearer <토큰> 을 꺼내 줌


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


USERS_DB = {
    "alice": {"username": "alice", "hashed_password": hash_password("password"), "role": "user"},
    "admin": {"username": "admin", "hashed_password": hash_password("admin1234"), "role": "admin"},
}


def create_access_token(data: dict, expires_delta: timedelta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)) -> str:
    # TODO 1: data 복사 → "exp" = 지금(UTC) + expires_delta → jwt.encode(…, SECRET_KEY, algorithm=ALGORITHM)
    pass


def credentials_error(detail: str) -> HTTPException:
    """(완성본 제공) 401 + Bearer 헤더"""
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    # TODO 2:
    #   ① jwt.decode로 payload 얻기
    #      ExpiredSignatureError → raise credentials_error("Token has expired")
    #      InvalidTokenError     → raise credentials_error("Invalid token")
    #   ② user = USERS_DB.get(payload.get("sub"))  → None이면 credentials_error("User not found")
    #   ③ user 반환
    pass


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    # TODO 3: user["role"]이 "admin"이 아니면 HTTPException(403, "Admin only") → 아니면 user 반환
    #   ※ 401 = 누구인지 모름 / 403 = 누구인지 알지만 권한 없음
    pass


# TODO 4: POST /token  (매개변수: form: OAuth2PasswordRequestForm = Depends())
#   ① user = USERS_DB.get(form.username)
#   ② user가 없거나 verify_password 실패 → raise credentials_error("Incorrect username or password")
#   ③ token = create_access_token({"sub": user["username"], "role": user["role"]})
#   ④ return {"access_token": token, "token_type": "bearer"}


# TODO 5: GET /me → {"username": …, "role": …}   (Depends(get_current_user))
#   ※ hashed_password는 응답에 넣지 않기 (채점 항목!)


# TODO 6: GET /admin → {"message": f"Welcome, {user['username']}"}   (Depends(require_admin))


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) Basic 인증(02)과 비교해 매 요청에 무엇이 오가는가? 왜 더 안전한가?
#   2) 토큰 payload에 role이 있는데, 왜 DB에서 user를 다시 조회할까? (권한이 바뀌었다면?)
#   3) 로그아웃하면 이미 발급된 토큰은 어떻게 될까? (JWT의 한계 → 짧은 만료 + 리프레시 토큰)
# ---------------------------------------------------------------------
