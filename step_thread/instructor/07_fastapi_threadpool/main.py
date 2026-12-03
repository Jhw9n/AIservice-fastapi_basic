# =====================================================================
#  [쓰레드 07] FastAPI와 쓰레드 — def vs async def  (강사용)
# =====================================================================
#  🎯 목표
#    - def 엔드포인트는 쓰레드 풀(기본 40개)에서 실행된다는 것을 확인한다.
#    - async def 안에서 time.sleep(동기 대기)을 쓰면 서버 전체가 막히는 것을 본다.
#    - async def에서는 await asyncio.sleep(비동기 대기)을 써야 한다.
#
#  ▶ 실행 순서
#    터미널 1 :  uvicorn main:app          (이 폴더에서)
#    터미널 2 :  python client.py          (동시 요청 5개씩 보내고 시간 측정)
#
#  ▶ 예상 결과 (요청 5개 동시, 실측)
#    /sync          약 1~1.6초 — 서로 다른 워커 쓰레드 5개가 동시에 처리
#    /async-block   약 5~5.5초 — 이벤트 루프(MainThread) 하나가 1초씩 차례로 막힘
#    /async-ok      약 1~1.5초 — MainThread 하나지만 await 동안 다른 요청 처리
#    ※ 첫 요청은 연결 준비 때문에 0.5초 정도 더 걸릴 수 있음
# =====================================================================
import asyncio
import threading
import time

from fastapi import FastAPI

app = FastAPI(title="쓰레드 실습 07")


def thread_name() -> str:
    # 워커 쓰레드는 이름이 모두 'AnyIO worker thread'라서 ID 끝자리를 붙여 구분
    t = threading.current_thread()
    return f"{t.name} #{t.ident % 10000}"


# ① def — FastAPI가 쓰레드 풀(AnyIO worker thread)에서 실행
@app.get("/sync")
def sync_endpoint():
    time.sleep(1)                 # 동기 대기 (DB 쿼리, 파일 읽기 등을 흉내)
    return {"type": "def + time.sleep", "thread": thread_name()}


# ② async def + time.sleep — 이벤트 루프(MainThread)를 1초간 멈춤 ❌
@app.get("/async-block")
async def async_block_endpoint():
    time.sleep(1)                 # await 없는 동기 대기 → 그동안 다른 요청 처리 불가
    return {"type": "async def + time.sleep", "thread": thread_name()}


# ③ async def + await asyncio.sleep — 기다리는 동안 다른 요청 처리 ✅
@app.get("/async-ok")
async def async_ok_endpoint():
    await asyncio.sleep(1)        # 비동기 대기 → 이벤트 루프가 다른 요청으로 넘어감
    return {"type": "async def + await asyncio.sleep", "thread": thread_name()}
