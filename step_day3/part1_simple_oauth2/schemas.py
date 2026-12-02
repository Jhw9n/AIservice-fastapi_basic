# schemas.py — 사용자 데이터 모델 (Pydantic)
from pydantic import BaseModel


class User(BaseModel):
    """사용자에게 보여 줘도 되는 정보 (응답용)"""
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None


class UserInDB(User):
    """DB에 저장되는 정보 — 비밀번호 해시 포함 (응답에 절대 노출 금지)"""
    hashed_password: str
