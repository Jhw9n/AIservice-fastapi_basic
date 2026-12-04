# =====================================================================
#  [비동기 03] 자동 채점 — pytest -v
#  요청 10개를 동시에 보내서 엔드포인트별 총 시간을 확인합니다 (SLEEP = 0.2초).
# =====================================================================
import asyncio
import time

import httpx
import pytest

import main

S = 0.2
N = 10


@pytest.fixture(autouse=True)
def fast_sleep(monkeypatch):
    monkeypatch.setattr(main, "SLEEP", S)


def burst(path: str, n: int = N):
    """path 로 n 개 요청을 동시에 보내고 (응답 목록, 총 시간) 반환"""
    async def run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            start = time.perf_counter()
            rs = await asyncio.gather(*(ac.get(path) for _ in range(n)))
            return rs, time.perf_counter() - start
    return asyncio.run(run())


def test_sync_runs_in_worker_thread():
    rs, _ = burst("/sync", 1)
    assert rs[0].json()["type"] == "sync"
    assert rs[0].json()["thread"] != "MainThread"         # 쓰레드풀의 작업 쓰레드


def test_async_runs_in_main_thread():
    rs, _ = burst("/async", 1)
    assert rs[0].json()["thread"] == "MainThread"         # 이벤트 루프 (메인 쓰레드)


def test_async_concurrent_is_fast():
    _, sec = burst("/async")
    assert sec < 3 * S                                    # 10개인데 약 0.2초


def test_sync_concurrent_is_also_fast():
    _, sec = burst("/sync")
    assert sec < 3 * S                                    # def 도 쓰레드풀 덕분에 약 0.2초


def test_blocking_in_async_is_slow():
    _, sec = burst("/blocking")
    assert sec >= N * S * 0.9                             # 10개 × 0.2초 = 약 2초 (하나씩)


def test_fixed_is_fast():
    rs, sec = burst("/fixed")
    assert sec < 3 * S
    assert rs[0].json()["type"] == "fixed"


def test_blocking_slows_down_other_endpoints():
    """/blocking 이 루프를 막는 동안 /async 요청도 함께 기다린다"""
    async def run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            start = time.perf_counter()

            async def timed_async():                      # /async 하나가 끝난 시점만 기록
                await ac.get("/async")
                return time.perf_counter() - start

            *_, async_done = await asyncio.gather(*(ac.get("/blocking") for _ in range(5)), timed_async())
            return async_done
    # 혼자라면 0.2초면 끝날 /async 가, /blocking 5개(약 1초)가 끝날 때까지 밀림
    assert asyncio.run(run()) >= 5 * S * 0.9
