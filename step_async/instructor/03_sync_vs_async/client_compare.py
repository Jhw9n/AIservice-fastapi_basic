# =====================================================================
#  [비동기 03] 교재 성능 측정 코드 — 정정본  (교재의 test_app.py)
# =====================================================================
#  ⚠️ 교재와 다른 점
#    1) 파일명 test_app.py → client_compare.py
#       (test_ 로 시작하면 pytest 가 채점 파일로 수집해서, 서버가 꺼져 있을 때 에러가 남)
#    2) 교재 비교는 "클라이언트 방식"도 다름 (sync: 하나씩 순서대로 / async: 한꺼번에)
#       → [3] 공정 비교에서 클라이언트 방식을 서로 바꿔서 다시 측정
#    3) aiohttp 응답을 async with 로 열고 읽어서 연결을 정상 반납
#
#  ▶ 준비 : pip install requests aiohttp
#  ▶ 실행 : 터미널 1) uvicorn main:app        터미널 2) python client_compare.py
# =====================================================================
import asyncio      # 비동기 프로그래밍을 위한 라이브러리
import time         # 시간 측정을 위한 라이브러리

import aiohttp      # 비동기 HTTP 요청을 위한 라이브러리
import requests     # 동기 HTTP 요청을 위한 라이브러리

BASE = "http://127.0.0.1:8000"


# 동기 API 호출 함수 — 요청을 하나 보내고, 응답이 올 때까지 기다린 뒤 다음 요청
def sync_call(url, times):
    start_time = time.time()                    # 시작 시간을 기록
    for _ in range(times):                      # 지정된 횟수만큼 반복
        requests.get(url)                       # 동기적으로 API 호출 (응답 올 때까지 멈춤)
    elapsed_time = time.time() - start_time     # 경과 시간을 계산
    print(f"  Sync  client → {url:<30} {elapsed_time:6.2f} seconds")


# 비동기 API 호출 함수 — 요청 times 개를 한꺼번에 보내고 모두 끝날 때까지 기다림
async def fetch(session, url):
    async with session.get(url) as resp:        # 응답을 열고
        return await resp.json()                # 본문까지 읽은 뒤 연결 반납


async def async_call(url, times):
    start_time = time.time()
    async with aiohttp.ClientSession() as session:              # 비동기 세션을 시작
        tasks = [fetch(session, url) for _ in range(times)]     # 코루틴 times 개 준비
        await asyncio.gather(*tasks)                            # 모두 동시에 실행 · 완료까지 대기
    elapsed_time = time.time() - start_time
    print(f"  Async client → {url:<30} {elapsed_time:6.2f} seconds")


if __name__ == "__main__":
    times = 10      # 호출 횟수

    print("[1] 교재 그대로: 동기 클라이언트 → /sync")
    sync_call(f"{BASE}/sync", times)                # 약 10초

    print("[2] 교재 그대로: 비동기 클라이언트 → /async")
    asyncio.run(async_call(f"{BASE}/async", times)) # 약 1초  ← 교재: "비동기가 10배 빠르다"

    print("[3] 공정 비교: 클라이언트를 서로 바꾸면?")
    sync_call(f"{BASE}/async", times)               # 약 10초 — 하나씩 보내면 async 엔드포인트도 10초
    asyncio.run(async_call(f"{BASE}/sync", times))  # 약 1초  — 동시에 보내면 def 엔드포인트도 1초!

    print("[4] 함정: async def 안의 time.sleep → 동시에 보내도")
    asyncio.run(async_call(f"{BASE}/blocking", times))  # 약 10초 — 서버가 하나씩 처리
