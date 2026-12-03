# =====================================================================
#  [비동기 03] 엔드포인트 4개 × 요청 방식 3가지 비교표  (httpx 사용)
# =====================================================================
#  ▶ 실행 : 터미널 1) uvicorn main:app        터미널 2) python bench.py
#  httpx 는 동기(Client)와 비동기(AsyncClient)를 같은 문법으로 쓸 수 있어 실무에서 많이 씀
# =====================================================================
import asyncio
import time

import httpx

BASE = "http://127.0.0.1:8000"
PATHS = ["/sync", "/async", "/blocking", "/fixed"]


def sequential(path: str, n: int) -> float:
    """n 개를 하나씩 순서대로"""
    start = time.perf_counter()
    with httpx.Client(base_url=BASE, timeout=60) as client:
        for _ in range(n):
            client.get(path)
    return time.perf_counter() - start


async def concurrent(path: str, n: int) -> float:
    """n 개를 한꺼번에"""
    # max_connections: httpx 기본 연결 수(100)보다 크게 보낼 때를 대비
    limits = httpx.Limits(max_connections=n)
    async with httpx.AsyncClient(base_url=BASE, timeout=60, limits=limits) as client:
        start = time.perf_counter()
        await asyncio.gather(*(client.get(path) for _ in range(n)))
        return time.perf_counter() - start


def main():
    with httpx.Client(base_url=BASE) as c:      # 어떤 쓰레드에서 실행되는지 먼저 확인
        for p in PATHS:
            print(f"  {p:<10} → thread = {c.get(p).json()['thread']}")

    print(f"\n{'엔드포인트':<12}{'순차 10개':>10}{'동시 10개':>10}{'동시 50개':>10}")
    for p in PATHS:
        a = sequential(p, 10)
        b = asyncio.run(concurrent(p, 10))
        c = asyncio.run(concurrent(p, 50))
        print(f"{p:<15}{a:>9.2f}s{b:>9.2f}s{c:>9.2f}s")


if __name__ == "__main__":
    main()
