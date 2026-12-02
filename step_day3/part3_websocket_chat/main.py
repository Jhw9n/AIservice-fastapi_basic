# =====================================================================
#  [Day3 실습 3] WebSocket 채팅 (블로그 코드 수정본)
# =====================================================================
#  파일 구조
#    main.py         ← 앱 + "/" 에서 index.html 제공
#    sockets.py      ← /ws/{token} WebSocket 라우터   (websockets.py 금지!)
#    connection.py   ← 접속 목록 관리 · broadcast
#    models.py       ← Message
#    dependencies.py ← 토큰(=사용자 id) → 이메일
#    index.html      ← 채팅 화면
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ 브라우저 창 2개로 http://127.0.0.1:8000 → 토큰 1, 2 입력 → Connect → 채팅
#  ▶ 검증 : pytest -v
# =====================================================================
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from sockets import router as socket_router

app = FastAPI(title="Day3 실습 3 - WebSocket Chat")
app.include_router(socket_router)

# 이 파일 기준 경로 + utf-8 지정
#  - 블로그: Path('index.html').read_text() → 다른 폴더에서 실행하면 파일을 못 찾고,
#    Windows에서는 기본 인코딩(cp949) 때문에 한글 HTML이 깨지거나 에러가 날 수 있음
INDEX_HTML = Path(__file__).parent / "index.html"


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML.read_text(encoding="utf-8")
