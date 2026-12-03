# =====================================================================
#  [인증 05] 세션 로그인 — SessionMiddleware  
# =====================================================================
#  📌 사용자 : alice / password · bob / 1234
#  📚 TODO 1 → 6 순서로 작성
#  ▶ 실행 : uvicorn main:app --reload   (itsdangerous 패키지 필요 — 수업용 .venv에 설치됨)
#  ✅ 채점 : pytest -v        (10개 모두 PASSED)
# =====================================================================
import base64
import json
import os
import secrets

import bcrypt
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

# TODO 1: 비밀 키 만들기
#   os.environ.get("SESSION_SECRET_KEY") 가 없으면 secrets.token_hex(32) 사용
#   ⚠️ os.environ.get(...)만 쓰면 값이 없을 때 None → 키가 문자열 "None"이 되어 누구나 위조 가능!
SESSION_SECRET_KEY = ""

app = FastAPI(title="인증 05 - Session")
# TODO 2: app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET_KEY, max_age=60 * 60)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


USERS_DB = {"alice": hash_password("password"), "bob": hash_password("1234")}


class LoginIn(BaseModel):
    username: str
    password: str


def get_session_user(request: Request) -> str:
    # TODO 3: request.session.get("username") → None이면 HTTPException(401, "Login required") → 아니면 반환
    pass


# TODO 4: POST /login (body: LoginIn, request: Request)
#   ① 해시 꺼내기 → 없거나 bcrypt.checkpw 실패 → 401 "Incorrect username or password"
#   ② request.session.clear()                  ← 이전 사용자의 세션 데이터 정리 (채점 항목!)
#   ③ request.session["username"] = body.username
#   ④ return {"message": f"{body.username} logged in"}


# TODO 5: GET /me → {"username": username}   (Depends(get_session_user))


# TODO 6-1: GET /visit → 세션의 "visits"를 1 증가 → {"username": …, "visits": …}  (로그인 필요)
# TODO 6-2: POST /logout → request.session.clear() → {"message": "logged out"}


@app.get("/peek")
def peek(request: Request):
    """(완성본 제공) 세션 쿠키 데이터 부분을 서버 키 없이 Base64로만 디코딩"""
    raw = request.cookies.get("session")
    if raw is None:
        return {"cookie": None}
    return {"cookie": raw, "decoded_without_key": json.loads(base64.b64decode(raw.split(".")[0]))}


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) /peek 결과를 보면 세션 쿠키는 "암호화"일까 "서명"일까?
#   2) 그렇다면 쿠키의 username을 admin으로 바꿔 보내면 어떻게 될까? (test_forged_cookie_is_rejected)
#   3) 세션 방식과 JWT 방식(04)의 차이를 "저장 위치 · 로그아웃 · 서버 여러 대" 관점에서 비교해 보자.
# ---------------------------------------------------------------------
