# =====================================================================
#  [비동기 02] 자동 채점 — pytest -v
#  - 대기 시간을 0.2초로 줄여서 빠르게 채점합니다.
#  - 동시 요청은 httpx.AsyncClient + ASGITransport 로 보냅니다 (서버 실행 불필요).
# =====================================================================
import asyncio
import time

import httpx
import pytest
from fastapi.testclient import TestClient

import main

D = 0.2
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def fast_delay(monkeypatch):
    monkeypatch.setattr(main, "FETCH_DELAY", D)
    monkeypatch.setattr(main, "DB_DELAY", D)


def test_root_book_example():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json() == {"message": "Hello, World!", "fetched_data": {"data": "some_data"}}


def test_sequential_takes_three_times():
    body = client.get("/mypage/1/sequential").json()
    assert body["elapsed"] >= 3 * D * 0.95                # 약 0.6초 (반올림 오차 허용)


def test_gather_takes_once():
    body = client.get("/mypage/1").json()
    assert body["elapsed"] < 2 * D


def test_same_data_both_ways():
    a = client.get("/mypage/1/sequential").json()
    b = client.get("/mypage/1").json()
    for key in ("user", "orders", "points"):
        assert a[key] == b[key]
    assert b["user"]["name"] == "alice" and b["points"] == 1200 and len(b["orders"]) == 2


def test_user_without_orders():
    body = client.get("/mypage/2").json()
    assert body["orders"] == [] and body["points"] == 0


@pytest.mark.parametrize("path", ["/mypage/99", "/mypage/99/sequential"])
def test_unknown_user_404(path):
    r = client.get(path)
    assert r.status_code == 404 and r.json() == {"detail": "User not found"}


def test_server_handles_other_requests_while_waiting():
    """요청 5개를 동시에 보내도 약 D초 — 기다리는 동안 다른 요청을 처리함"""
    async def run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            start = time.perf_counter()
            rs = await asyncio.gather(*(ac.get("/") for _ in range(5)))
            return rs, time.perf_counter() - start

    rs, sec = asyncio.run(run())
    assert all(r.status_code == 200 for r in rs)
    assert sec < 2 * D
