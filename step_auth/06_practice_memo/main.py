# =====================================================================
#  [인증 06] 종합 과제 — 회원가입 + JWT 로그인 + 내 메모 API  
# =====================================================================
#  📝 요구사항
#    1) POST /signup        username 3~20자, password 8~50자 → 201 {"username"}
#                           이미 있으면 409 "Username already exists" / 비밀번호는 bcrypt 해시로 저장
#    2) POST /token         form 로그인 → {"access_token", "token_type": "bearer"} / 실패 401
#    3) POST /memos         로그인 필요 → 201 {"id", "owner", "content"}  (content 1~200자)
#    4) GET  /memos         "내" 메모만 목록으로
#    5) DELETE /memos/{id}  없으면 404 "Memo not found" / 남의 것 403 "Not your memo"
#                           내 것이면 삭제 → {"message": "deleted"}
#    6) 만료 토큰 → 401 "Token has expired" / 잘못된 토큰 → 401 "Invalid token"
#
#  💡 04(JWT API)의 코드를 참고하세요. 같은 패턴입니다.
#  ▶ 실행 : uvicorn main:app --reload → /docs 에서 signup → Authorize → memos
#  ✅ 채점 : pytest -v        (12개 모두 PASSED)
# =====================================================================
import os
from datetime import datetime, timedelta, timezone
from itertools import count

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt import ExpiredSignatureError, InvalidTokenError
from pydantic import BaseModel, Field

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-secret-key-change-me-0123456789")
ALGORITHM = "HS256"

app = FastAPI(title="인증 06 - 메모 API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

USERS: dict[str, str] = {}          # username → bcrypt 해시   (채점에서 직접 확인함)
MEMOS: dict[int, dict] = {}         # id → {"id", "owner", "content"}
memo_ids = count(1)                 # next(memo_ids) → 1, 2, 3 …


# TODO 1: SignupIn (username, password — Field로 길이 제한), MemoIn (content) 모델
class SignupIn(BaseModel):
    pass


class MemoIn(BaseModel):
    pass


def create_access_token(username: str, minutes: int = 30) -> str:
    # TODO 2: {"sub": username, "exp": 지금(UTC) + minutes분} 으로 토큰 생성
    #   ※ 채점에서 minutes=-1 로 만료 토큰을 만들어 확인함
    pass


def get_current_username(token: str = Depends(oauth2_scheme)) -> str:
    # TODO 3: 토큰 검증 → username 반환
    #   만료 → 401 "Token has expired" / 그 외 → 401 "Invalid token"
    #   sub가 USERS에 없어도 → 401 "Invalid token"
    #   (401에는 headers={"WWW-Authenticate": "Bearer"})
    pass


# TODO 4: POST /signup   (status_code=201)
# TODO 5: POST /token
# TODO 6: POST /memos    (status_code=201)
# TODO 7: GET  /memos
# TODO 8: DELETE /memos/{memo_id}
#   ※ 순서 주의: 먼저 "있는지(404)" → 그다음 "내 것인지(403)"


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 남의 메모 삭제를 404로 응답하는 서비스도 있다. 403과 비교해 장단점은?
#   2) 서버를 재시작하면 회원과 메모가 사라진다. 7.1에서 배운 ORM으로 바꾸려면 무엇을 고쳐야 할까?
# ---------------------------------------------------------------------
