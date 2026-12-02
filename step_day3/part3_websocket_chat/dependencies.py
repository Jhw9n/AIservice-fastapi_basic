# dependencies.py — 토큰 → 사용자 (실습용: 토큰 = 사용자 id)

# 하드코딩된 사용자 데이터 (실제로는 DB 조회 / JWT 검증 → 과제)
users = {
    1: {"email": "user1@example.com"},
    2: {"email": "user2@example.com"},
    3: {"email": "user3@example.com"},
}


class InvalidToken(Exception):
    """토큰이 잘못되었을 때 — 메시지가 WebSocket close의 reason이 됨"""


def get_current_username(token: str) -> str:
    # 블로그는 HTTPException을 쓰지만, WebSocket 연결 중에는 HTTP 응답을 보낼 수 없음
    # → 일반 예외를 내고, 엔드포인트에서 "accept 후 1008로 close" 처리 (sockets.py)
    try:
        user_id = int(token)
    except ValueError:
        raise InvalidToken("Invalid token format")
    user = users.get(user_id)
    if user is None:
        raise InvalidToken("User not found")
    return user["email"]
