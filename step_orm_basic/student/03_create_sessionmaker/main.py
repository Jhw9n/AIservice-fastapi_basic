# =====================================================================
#  [7.1 실습 03] 데이터 입력 — 두 번째 방안: sessionmaker  
# =====================================================================
#  🎯 목표
#    - sessionmaker로 세션 "공장(factory)" SessionLocal을 만든다.
#    - 함수 안에서 세션을 직접 생성·종료한다.
#    - autoflush 옵션의 차이를 직접 확인한다.
#
#  📚 작업 순서 : STEP 1 → 4
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ 테스트
#    curl -X POST "http://127.0.0.1:8000/users/" -H "Content-Type: application/json" -d "{\"username\":\"smuser\", \"email\":\"smuser@example.com\"}"
#    curl "http://127.0.0.1:8000/autoflush-test"
#    기대 결과 → {"autoflush=True": "commit 전에 조회됨", "autoflush=False": "commit 전에 조회 안 됨"}
# =====================================================================

from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI()

DATABASE_URL = ""    # TODO 1-1
# TODO 1-2: engine = create_engine(DATABASE_URL)

# ---------------------------------------------------------------------
# STEP 1. 세션 공장
# ---------------------------------------------------------------------
# TODO 1-3: SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
#   autocommit=False : 직접 commit() 해야 저장 (SQLAlchemy 2.0은 False만 가능)
#   autoflush=False  : 쿼리 전에 자동 flush 하지 않음
#   bind=engine      : 사용할 DB 엔진


# ---------------------------------------------------------------------
# STEP 2. Base / User / UserCreate / create_all  (실습 02와 동일)
# ---------------------------------------------------------------------
# TODO 2


# ---------------------------------------------------------------------
# STEP 3. 입력 API — 세션을 직접 만들고 닫기
# ---------------------------------------------------------------------
# TODO 3: POST /users/   (매개변수: user: UserCreate  ← Depends 없음!)
#   ① db = SessionLocal()
#   ② db_user = User(...) → db.add → db.commit → db.refresh
#   ③ db.close()            ← 직접 닫기
#   ④ {"id": ..., "username": ..., "email": ...} 반환


# ---------------------------------------------------------------------
# STEP 4. autoflush 차이 확인 API
# ---------------------------------------------------------------------
# TODO 4: GET /autoflush-test
#   result = {}
#   for autoflush in (True, False):
#       factory = sessionmaker(autoflush=autoflush, bind=engine)
#       db = factory()
#       try:
#           ① db.add(User(username="__autoflush_test__", email="test@example.com"))   ← commit 안 함
#           ② found = db.query(User).filter_by(username="__autoflush_test__").first()
#           ③ result[f"autoflush={autoflush}"] = "commit 전에 조회됨" if found else "commit 전에 조회 안 됨"
#           ④ db.rollback()      ← 저장하지 않고 취소
#       finally:
#           db.close()
#   return result


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 같은 username으로 두 번 요청하면 ③ db.close()는 실행될까요? 왜 문제일까요?
#   2) 실습 02(Depends) 방식과 비교해 장단점을 정리해 보세요.
# ---------------------------------------------------------------------
