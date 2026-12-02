# models.py — 채팅 메시지 모델
from typing import Literal

from pydantic import BaseModel


class Message(BaseModel):
    type: Literal["chat", "system"] = "chat"   # 일반 채팅 / 입장·퇴장 알림 구분
    username: str
    text: str
