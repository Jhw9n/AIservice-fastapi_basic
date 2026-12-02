# =====================================================================
#  [Day3 실습 1] Simple OAuth2 — Password + Bearer 흐름 익히기
# =====================================================================
#  파일 구조
#    main.py        ← 앱 생성 + 라우터 등록 (지금 이 파일)
#    schemas.py     ← User / UserInDB 모델
#    auth.py        ← 가짜 DB · 사용자 조회 · 가짜 해시
#    auth_token.py  ← 토큰 → 사용자 의존성 (token.py로 이름 짓지 말 것!)
#    routers.py     ← /token, /users/me
#
#  ▶ 실행 : uvicorn main:app --reload      (또는 python main.py → 5005번 포트)
#  ▶ /docs → [Authorize] → johndoe / secret → GET /users/me
#  ▶ 검증 : pytest -v
# =====================================================================
from fastapi import FastAPI

from routers import router

app = FastAPI(title="Day3 실습 1 - Simple OAuth2")
app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", port=5005)
