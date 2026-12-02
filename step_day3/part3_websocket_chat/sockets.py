# sockets.py — WebSocket 라우터
# ⚠️ 파일 이름을 websockets.py로 하면 안 됩니다!
#    uvicorn이 쓰는 websockets 라이브러리를 가려서 서버가 시작되지 않습니다 (실측:
#    ImportError: cannot import name '__version__' from 'websockets')
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from connection import manager
from dependencies import InvalidToken, get_current_username
from models import Message

router = APIRouter()


@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    try:
        username = get_current_username(token)
    except InvalidToken as e:
        # accept 하기 전에 예외를 내면 uvicorn은 HTTP 403으로 거절 → 브라우저는 이유를 모름 (실측)
        # accept 후 1008(정책 위반) + reason으로 닫으면 브라우저 onclose에서 이유를 볼 수 있음
        await websocket.accept()
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason=str(e))
        return

    await manager.connect(websocket)
    await manager.broadcast(Message(type="system", username=username, text="joined the chat").model_dump_json())
    try:
        while True:
            data = await websocket.receive_text()   # 메시지가 올 때까지 대기 (await → 다른 연결 처리 가능)
            message = Message(username=username, text=data)
            await manager.broadcast(message.model_dump_json())   # 블로그: message.json() (사용 중단)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        # 퇴장 알림도 JSON으로 → 클라이언트의 JSON.parse가 깨지지 않음
        await manager.broadcast(Message(type="system", username=username, text="left the chat").model_dump_json())
