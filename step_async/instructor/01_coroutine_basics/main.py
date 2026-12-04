# =====================================================================
#  [비동기 01] 코루틴 기본 — async / await / gather / create_task  (강사용)
# =====================================================================
#  🎯 목표
#    - async def 함수를 "호출"하면 실행되지 않고 코루틴 객체가 만들어짐을 안다.
#    - await 는 "기다리는 동안 이벤트 루프에 양보"한다는 뜻임을 안다.
#    - 순차 await  vs  asyncio.gather  vs  asyncio.create_task 의 시간 차이를 측정한다.
#    - async 함수 안에서 time.sleep 을 쓰면 동시 실행이 깨지는 것을 확인한다.
#
#  ▶ 실행 : python main.py          (서버 아님 — 그냥 파이썬 파일)
#  ✅ 검증 : pytest -v              (8개 PASSED)
# =====================================================================
import asyncio          # 파이썬 표준 비동기 라이브러리 (설치 불필요)
import time

# 프로그램 시작 시각 — 로그에 "몇 초 지점에서 일어났는지" 찍기 위함
START = time.perf_counter()     # perf_counter: 시간 "측정"용 고정밀 시계 (time.time 보다 정확)


def elapsed() -> str:
    """시작 후 몇 초 지났는지 문자열로 (예: ' 1.00s')"""
    return f"{time.perf_counter() - START:5.2f}s"


# ---------------------------------------------------------------------
# [1] 교재 예제 — func1(2초) 과 func2(1초) 를 동시에
# ---------------------------------------------------------------------
async def func1():
    print("func1: Start")
    await asyncio.sleep(2)      # 2초 "기다리는 동안" 이벤트 루프는 다른 코루틴(func2)을 실행
    print("func1: End")


async def func2():
    print("func2: Start")
    await asyncio.sleep(1)      # 1초 대기 → func1 보다 먼저 끝남
    print("func2: End")


async def book_example():
    # gather: 여러 코루틴을 한꺼번에 실행하고, 전부 끝날 때까지 기다림
    # → 총 시간 = 가장 긴 것(2초)  (1초 + 2초 = 3초가 아님!)
    await asyncio.gather(func1(), func2())


# ---------------------------------------------------------------------
# [2] 실무형 예: 아침 준비 — 물 끓이기 · 토스트 굽기 · 계란 삶기
#     "기다리는 일(I/O)"이 많을 때 비동기가 효과를 냄
#     (실무의 DB 조회 · 외부 API 호출 · 파일 다운로드가 모두 '기다리는 일')
# ---------------------------------------------------------------------
async def cook(name: str, seconds: float) -> str:
    """요리 하나 — seconds 초 동안 기다린 뒤 결과 문자열 반환"""
    print(f"  [{elapsed()}] {name} 시작")
    await asyncio.sleep(seconds)    # ★ 비동기 대기: 기다리는 동안 다른 요리가 진행됨
    print(f"  [{elapsed()}] {name} 끝")
    return f"{name} 완료"           # 코루틴도 return 값을 가질 수 있음 → await 결과로 받음


async def run_sequential(jobs: list[tuple[str, float]]) -> list[str]:
    """① 순차 await — 하나 끝나야 다음 시작 → 총 시간 = 합계"""
    results = []
    for name, seconds in jobs:
        result = await cook(name, seconds)   # 여기서 끝날 때까지 다음 줄로 안 넘어감
        results.append(result)
    return results


async def run_concurrent(jobs: list[tuple[str, float]]) -> list[str]:
    """② asyncio.gather — 한꺼번에 시작 → 총 시간 = 가장 긴 것"""
    # cook(...) 을 호출만 해서 코루틴 객체 목록을 만들고, gather 에 펼쳐서(*) 넘김
    coros = [cook(name, seconds) for name, seconds in jobs]
    results = await asyncio.gather(*coros)
    # ★ gather 결과는 "끝난 순서"가 아니라 "넘긴 순서" 그대로
    return list(results)


async def run_with_tasks(jobs: list[tuple[str, float]]) -> list[str]:
    """③ asyncio.create_task — 만드는 즉시 백그라운드에서 출발"""
    # create_task: 코루틴을 이벤트 루프에 등록 → 다음 await 지점부터 바로 실행 시작
    tasks = [asyncio.create_task(cook(name, seconds)) for name, seconds in jobs]
    print(f"  [{elapsed()}] 태스크 {len(tasks)}개 등록 — 기다리는 동안 다른 일을 할 수 있음")

    results = []
    for task in tasks:              # 순서대로 await 해도, 이미 모두 동시에 달리는 중
        results.append(await task)
    return results


async def blocking_cook(name: str, seconds: float) -> str:
    """❌ 잘못된 예 — async 함수 안에서 time.sleep (블로킹)"""
    print(f"  [{elapsed()}] {name} 시작 (블로킹)")
    time.sleep(seconds)             # await 가 없음 → 이벤트 루프 전체가 멈춤 → 다른 코루틴도 못 움직임
    print(f"  [{elapsed()}] {name} 끝 (블로킹)")
    return f"{name} 완료"


async def run_blocking(jobs: list[tuple[str, float]]) -> list[str]:
    """gather 로 묶어도 blocking_cook 은 하나씩 실행됨 → 총 시간 = 합계"""
    return list(await asyncio.gather(*(blocking_cook(n, s) for n, s in jobs)))


def coroutine_is_not_run() -> str:
    """async 함수를 await 없이 호출하면? → 실행되지 않고 '코루틴 객체'만 생김"""
    coro = cook("호출만 함", 0)        # 이 줄에서는 '시작' 출력조차 안 나옴
    kind = type(coro).__name__        # 'coroutine'
    coro.close()                      # 실행 안 한 코루틴 정리 (안 하면 'never awaited' 경고)
    return kind


# ---------------------------------------------------------------------
# 실행부 — python main.py
# ---------------------------------------------------------------------
JOBS = [("물 끓이기", 3), ("토스트 굽기", 2), ("계란 삶기", 1)]


async def main():
    global START

    print("=" * 60)
    print("[0] async 함수를 await 없이 호출하면? →", coroutine_is_not_run())

    print("=" * 60, "\n[1] 교재 예제 (gather)")
    t = time.perf_counter()
    await book_example()
    print(f"→ 걸린 시간: {time.perf_counter() - t:.2f}초  (3초가 아니라 2초)")

    for title, runner in [("[2] 순차 await", run_sequential),
                          ("[3] asyncio.gather", run_concurrent),
                          ("[4] asyncio.create_task", run_with_tasks),
                          ("[5] ❌ async 안의 time.sleep", run_blocking)]:
        print("=" * 60, f"\n{title}")
        START = time.perf_counter()
        results = await runner(JOBS)
        print(f"→ 결과: {results}")
        print(f"→ 걸린 시간: {time.perf_counter() - START:.2f}초")


if __name__ == "__main__":
    # asyncio.run: 이벤트 루프를 만들고 → main() 코루틴을 끝까지 실행 → 루프를 닫음
    # (프로그램에서 딱 한 번, 가장 바깥에서 호출. FastAPI 에서는 uvicorn 이 대신 해 줌)
    asyncio.run(main())
