# routers.py — API 엔드포인트
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from auth import fake_hash_password, fake_users_db
from auth_token import get_current_active_user
from schemas import User, UserInDB

router = APIRouter()


@router.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """form 데이터(username, password)로 로그인 → 토큰 발급"""
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    if fake_hash_password(form_data.password) != user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    return {"access_token": user.username, "token_type": "bearer"}


# ★ response_model=User → 응답에서 hashed_password가 빠짐
#   (블로그 원본에는 없어서 응답에 hashed_password가 그대로 노출됨 — 실측)
@router.get("/users/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user
