# =====================================================================
#  [비동기 03] def vs async def — FastAPI 는 어떻게 실행할까?  (강사용)
# =====================================================================
#  🎯 목표
#    - 교재의 /sync, /async 성능 비교를 직접 측정한다.
#    - "async 라서 빠른 것"이 아니라 "기다리는 동안 다른 요청을 처리하느냐"가 핵심임을 안다.
#    - 가장 흔한 실수: async def 안에서 블로킹 함수(time.sleep, requests 등) 호출 → 서버 전체가 멈춤
#    - 해결: 비동기 라이브러리로 바꾸거나, run_in_threadpool 로 쓰레드에 넘긴다.
#
#  📌 FastAPI 실행 규칙 (★ 이 단계의 핵심)
#     def 엔드포인트       → 쓰레드풀(기본 40개)의 "작업 쓰레드"에서 실행   → 블로킹 OK
#     async def 엔드포인트 → "메인 쓰레드의 이벤트 루프"에서 실행           → 블로킹 금지! await 만
#
#  ▶ 실행 : uvicorn main:app             (측정할 때는 --reload 없이)
#  ▶ 측정 : 다른 터미널에서  python client_compare.py   (교재 코드 정정본)
#                            python bench.py            (4개 엔드포인트 비교표)
#  ✅ 검증 : pytest -v   (7개 PASSED)
# =====================================================================
import asyncio
import threading
import time

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool

app = FastAPI(title="비동기 03 - def vs async def")

SLEEP = 1.0     # "외부 작업" 1번에 걸리는 시간(초) — 테스트에서는 0.2로 줄임


def info(kind: str, start: float) -> dict:
    """응답 공통 형식 — 어떤 쓰레드에서 실행됐는지도 함께 보여 줌"""
    return {
        "type": kind,
        "elapsed_time": round(time.perf_counter() - start, 3),
        "thread": threading.current_thread().name,   # MainThread / AnyIO worker thread
    }


# ---------------------------------------------------------------------
# [1] 동기 처리 (교재) — def + time.sleep
#     FastAPI 가 이 함수를 쓰레드풀에서 실행 → 메인 이벤트 루프는 막히지 않음
#     → 동시에 10개가 와도 쓰레드 10개가 각자 1초씩 → 약 1초
# ---------------------------------------------------------------------
@app.get("/sync")
def read_sync_item():
    start = time.perf_counter()
    time.sleep(SLEEP)                       # 블로킹이지만, 작업 쓰레드 하나만 멈춤
    return info("sync", start)


# ---------------------------------------------------------------------
# [2] 비동기 처리 (교재) — async def + await asyncio.sleep
#     이벤트 루프에서 실행. await 하는 동안 루프는 다른 요청을 처리
#     → 동시에 10개가 와도 약 1초 (쓰레드 1개로!)
# ---------------------------------------------------------------------
@app.get("/async")
async def read_async_item():
    start = time.perf_counter()
    await asyncio.sleep(SLEEP)              # 논블로킹 대기 — 루프에 양보
    return info("async", start)


# ---------------------------------------------------------------------
# [3] ❌ 흔한 실수 — async def 안에서 time.sleep
#     이벤트 루프(메인 쓰레드)가 통째로 1초간 멈춤 → 그동안 "모든 요청"이 대기
#     → 동시에 10개면 1+1+…= 약 10초.  /sync, /async 요청까지 같이 느려짐!
#     실무에서는 time.sleep 대신 requests.get(), pymysql 쿼리, 무거운 파일 읽기 등이 같은 문제를 일으킴
# ---------------------------------------------------------------------
@app.get("/blocking")
async def read_blocking_item():
    start = time.perf_counter()
    time.sleep(SLEEP)                       # ❌ await 없는 블로킹 호출
    return info("blocking", start)


# ---------------------------------------------------------------------
# [4] ✅ 해결 — 블로킹 함수를 쓰레드풀로 넘기고 await
#     (비동기 버전 라이브러리가 없는 코드를 async def 에서 꼭 써야 할 때)
# ---------------------------------------------------------------------
@app.get("/fixed")
async def read_fixed_item():
    start = time.perf_counter()
    await run_in_threadpool(time.sleep, SLEEP)  # = FastAPI 가 def 엔드포인트에 해 주는 것과 같은 방식
    # 표준 라이브러리 방식: await asyncio.to_thread(time.sleep, SLEEP)
    return info("fixed", start)

# ---------------------------------------------------------------------
# 💡 선택 기준
#   - await 할 비동기 라이브러리(httpx.AsyncClient, asyncio.sleep, aiomysql, SQLAlchemy AsyncSession)를 쓴다 → async def
#   - 블로킹 라이브러리(requests, pymysql, 일반 SQLAlchemy Session, time.sleep)를 쓴다         → def
#   - 잘 모르겠다 → def  (느릴 수는 있어도 서버 전체가 멈추지는 않음)
# ---------------------------------------------------------------------
