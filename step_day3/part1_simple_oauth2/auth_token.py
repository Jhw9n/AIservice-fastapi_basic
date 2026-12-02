# auth_token.py — 토큰 → 사용자 (의존성)
# ⚠️ 파일 이름을 token.py로 하면 안 됩니다! 파이썬 표준 모듈 token을 가려서
#    FastAPI를 import 하는 순간 ImportError가 납니다 (실측).
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from auth import fake_users_db, get_user
from schemas import User, UserInDB

# Authorization: Bearer <토큰> 헤더에서 토큰을 꺼내 줌 (없으면 자동으로 401)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def fake_decode_token(token: str) -> UserInDB | None:
    # 실습 1에서는 "토큰 = username" (진짜 토큰이 아님 → 실습 2에서 JWT로 교체)
    return get_user(fake_users_db, token)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
