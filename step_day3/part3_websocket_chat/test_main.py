# 실습 3 자동 검증 — pytest -v
import json

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from main import app

client = TestClient(app)


def recv(ws) -> dict:
    return json.loads(ws.receive_text())


def test_index_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "WebSocket Chat" in r.text


def test_join_message_is_json():
    with client.websocket_connect("/ws/1") as a:
        assert recv(a) == {"type": "system", "username": "user1@example.com", "text": "joined the chat"}


def test_broadcast_to_all():
    with client.websocket_connect("/ws/1") as a:
        recv(a)                                   # a의 입장 알림
        with client.websocket_connect("/ws/2") as b:
            recv(a); recv(b)                      # b의 입장 알림 (둘 다 받음)
            a.send_text("hello")
            expected = {"type": "chat", "username": "user1@example.com", "text": "hello"}
            assert recv(a) == expected
            assert recv(b) == expected


def test_leave_message_is_json():
    with client.websocket_connect("/ws/1") as a:
        recv(a)
        with client.websocket_connect("/ws/2") as b:
            recv(a); recv(b)
        # b가 나감 → a는 JSON 형식의 퇴장 알림을 받음 (블로그 원본은 평문)
        assert recv(a) == {"type": "system", "username": "user2@example.com", "text": "left the chat"}


@pytest.mark.parametrize("token, reason", [("abc", "Invalid token format"), ("99", "User not found")])
def test_invalid_token_closed_with_1008(token, reason):
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect(f"/ws/{token}") as ws:
            ws.receive_text()
    assert exc.value.code == 1008
    assert exc.value.reason == reason
