# =====================================================================
#  [인증 07] Refresh Token — 회전(rotation) + 재사용 감지
# =====================================================================
#  📖 먼저 읽기 : refresh_token_개념.md
#  📌 사용자 : alice / password
#  📚 TODO 1 → 8 순서로 작성
#  ▶ 실행 : uvicorn main:app --reload
#  ✅ 채점 : pytest -v        (14개 모두 PASSED)
# =====================================================================
import os
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt import ExpiredSignatureError, InvalidTokenError
from pydantic import BaseModel

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-secret-key-change-me-0123456789")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = timedelta(minutes=15)     # 짧게: 탈취돼도 피해 시간이 짧음
REFRESH_TOKEN_EXPIRE = timedelta(days=1)        # 길게: 그동안 다시 로그인할 필요 없음

app = FastAPI(title="인증 07 - Refresh Token")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


USERS_DB = {
    "alice": {"username": "alice", "hashed_password": hash_password("password"), "role": "user"},
}

# 서버 쪽 refresh token 저장소  (실무: DB 테이블 또는 Redis)
#   jti(토큰 고유 번호) → {"username", "family", "revoked", "reason"}
#   family : 같은 로그인에서 회전으로 이어진 토큰 묶음 (기기 하나)
#   reason : None / "rotated"(사용 후 교체됨) / "logout" / "reuse"(재사용 감지로 폐기)
REFRESH_STORE: dict[str, dict] = {}

class RefreshIn(BaseModel):
    refresh_token: str


def now() -> datetime:
    return datetime.now(timezone.utc)


def unauthorized(detail: str) -> HTTPException:
    """(완성본 제공) 401 + Bearer 헤더"""
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def create_access_token(username: str, role: str, expires: timedelta = ACCESS_TOKEN_EXPIRE) -> str:
    # TODO 1: payload = {"sub": username, "role": role, "type": "access", "exp": now() + expires}
    #         → jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM) 반환
    #   ※ "type"이 핵심: 나중에 access / refresh를 구분하는 표시
    payload = {"sub": username, "role": role, "type": "access", "exp": now() + expires}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(username: str, family: str | None = None,
                         expires: timedelta = REFRESH_TOKEN_EXPIRE) -> str:
    # TODO 2:
    #   ① jti = uuid.uuid4().hex                 ← 토큰마다 고유 번호
    #   ② family = family or uuid.uuid4().hex    ← 없으면(새 로그인) 새 family
    #   ③ REFRESH_STORE[jti] = {"username": username, "family": family, "revoked": False, "reason": None}
    #   ④ payload = {"sub", "type": "refresh", "jti", "family", "exp": now() + expires} → encode 반환
    jti = uuid.uuid4().hex
    family = family or uuid.uuid4().hex
    REFRESH_STORE[jti]= {"username" : username,
                          "family"   : family,
                          "revoked"  : False,
                          "reason"   : None
                         }
    payload = {
          "sub": username,
          "type" : "refresh",
          "jti" : jti,
          "family" : family,
          "exp" : now() + expires,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)




def issue_tokens(user: dict, family: str | None = None) -> dict:
    # TODO 3: 아래 dict 반환
    #   {"access_token": create_access_token(...), "refresh_token": create_refresh_token(user["username"], family),
    #    "token_type": "bearer", "expires_in": int(ACCESS_TOKEN_EXPIRE.total_seconds())}
    return {"access_token": create_access_token(user["username"],user["role"]), "refresh_token": create_refresh_token(user["username"], family),
            "token_type": "bearer", "expires_in": int(ACCESS_TOKEN_EXPIRE.total_seconds())}


def decode_token(token: str, expected_type: str) -> dict:
    # TODO 4:
    #   ① jwt.decode(...)
    #      ExpiredSignatureError → expected_type이 "access"면 "Token has expired",
    #                              "refresh"면 "Refresh token has expired"  (raise unauthorized(...))
    #      InvalidTokenError     → "Invalid token"
    #   ② payload.get("type") != expected_type → "Invalid token type"
    #   ③ payload 반환
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError:
        if expected_type == "access":
            raise unauthorized("Token has expired")
        raise unauthorized("Refresh token has expired")
    except InvalidTokenError:   # 위조, 형식 오류
        raise unauthorized("Invalid token")
    if payload.get("type") != expected_type:
        raise unauthorized("Invalid token type")
    return payload

# 같은 로그인(family)의 토큰을 폐기
def revoke_family(family: str, reason: str) -> None:
    # TODO 5: REFRESH_STORE의 모든 기록 중 family가 같고 아직 revoked가 아닌 것을
    #         revoked=True, reason=reason 으로 바꾸기
    for record in REFRESH_STORE.values():
        if record["family"] == family and not record["revoked"]:
            record["revoked"] = True
            record["reason"]  = reason


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """(완성본 제공) access token → 사용자"""
    payload = decode_token(token, "access")
    user = USERS_DB.get(payload["sub"])
    if user is None:
        raise unauthorized("User not found")
    return user


@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    """(완성본 제공) 04와 같음 — 마지막에 issue_tokens로 두 토큰을 함께 발급"""
    user = USERS_DB.get(form.username)
    if user is None or not bcrypt.checkpw(form.password.encode(), user["hashed_password"].encode()):
        raise unauthorized("Incorrect username or password")
    return issue_tokens(user)


@app.post("/refresh")
def refresh(body: RefreshIn):
    # TODO 6: ★ 이 실습의 핵심
    #   ① payload = decode_token(body.refresh_token, "refresh")
    #   ② record = REFRESH_STORE.get(payload["jti"]) → None이면 "Invalid refresh token"
    #   ③ record["revoked"]가 True이면
    #        reason이 "rotated" → 이미 쓴 토큰이 또 옴 = 탈취 의심
    #                              revoke_family(record["family"], "reuse") 후 "Refresh token reuse detected"
    #        그 외(logout, reuse)  → "Refresh token revoked"
    #   ④ 회전: record["revoked"], record["reason"] = True, "rotated"
    #   ⑤ user = USERS_DB.get(payload["sub"]) → None이면 "User not found"
    #   ⑥ return issue_tokens(user, family=record["family"])     ← 같은 family 유지!
    payload = decode_token(body.refresh_token, "refresh")
    record = REFRESH_STORE.get(payload["jti"])
    if record is None:
        raise unauthorized("Invalid refresh token")

    if record["revoked"]:
        if record["reason"]  == "rotated":
            revoke_family(record["family"],"reuse")
            raise unauthorized("Refresh token reuse detected")
        raise unauthorized("Refresh token revoked")
    record["revoked"] = True
    record["reason"] = "rotated"
    user = USERS_DB.get(payload["sub"])
    if user is None:
        raise unauthorized("User not found")
    return issue_tokens(user, family=record["family"])


@app.post("/logout")
def logout(body: RefreshIn):
    # TODO 7: decode_token(…, "refresh") → record가 있으면 revoke_family(record["family"], "logout")
    #         → {"message": "logged out"}
    payload = decode_token(body.refresh_token, "refresh")
    record = REFRESH_STORE.get(payload["jti"])
    if record is not None:
        revoke_family(record["family"],"logout")
    return {"message": "logged out"}


@app.get("/me")
def read_me(user: dict = Depends(get_current_user)):
    # TODO 8: {"username": …, "role": …} 반환 (해시 제외)
    return {"username": user["username"], "role": user["role"]}


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) access를 15분이 아니라 7일로 하면 refresh token이 필요할까? 무엇이 위험할까?
#   2) refresh token은 왜 서버에 저장할까? access token은 왜 저장하지 않을까?
#   3) 로그아웃했는데 /me가 아직 200인 이유는? 어떻게 줄일 수 있을까?
#   4) 회전을 하지 않으면(같은 refresh를 7일 내내 쓰면) 탈취됐을 때 어떻게 될까?
# ---------------------------------------------------------------------
