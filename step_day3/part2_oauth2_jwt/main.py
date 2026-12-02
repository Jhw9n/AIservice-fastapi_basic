# =====================================================================
#  [Day3 실습 2] OAuth2 + JWT — 파일 분리 구조 (블로그 코드 수정본)
# =====================================================================
#  import 방향 (한쪽으로만 → 순환 import 없음)
#    main → routers → dependencies → db → security → config
#                              └────→ models
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ /docs → [Authorize] → johndoe / secret → /users/me/ , /users/me/items/
#  ▶ 검증 : pytest -v
# =====================================================================
from fastapi import FastAPI

from routers import router

app = FastAPI(title="Day3 실습 2 - OAuth2 + JWT")
app.include_router(router)
