# =====================================================================
#  [비동기 01] 자동 채점 — pytest -v
#  async 함수는 asyncio.run(...) 으로 실행해서 결과와 걸린 시간을 확인합니다.
# =====================================================================
import asyncio
import time

import main

JOBS = [("A", 0.3), ("B", 0.2), ("C", 0.1)]     # 합계 0.6초 · 최대 0.3초


def timed(coro):
    """코루틴을 실행하고 (결과, 걸린 시간) 반환"""
    start = time.perf_counter()
    result = asyncio.run(coro)
    return result, time.perf_counter() - start


def test_calling_async_function_returns_coroutine():
    assert main.coroutine_is_not_run() == "coroutine"


def test_cook_returns_result():
    result, sec = timed(main.cook("라면", 0.1))
    assert result == "라면 완료"
    assert sec >= 0.1


def test_book_example_order(capsys):
    _, sec = timed(main.book_example())
    lines = capsys.readouterr().out.split()
    assert lines == ["func1:", "Start", "func2:", "Start", "func2:", "End", "func1:", "End"]
    assert 1.9 < sec < 2.5                                # 3초가 아니라 2초


def test_sequential_takes_sum():
    result, sec = timed(main.run_sequential(JOBS))
    assert result == ["A 완료", "B 완료", "C 완료"]
    assert sec >= 0.6


def test_gather_takes_max():
    _, sec = timed(main.run_concurrent(JOBS))
    assert sec < 0.45


def test_gather_keeps_input_order():
    result, _ = timed(main.run_concurrent(JOBS))           # 끝나는 순서는 C → B → A
    assert result == ["A 완료", "B 완료", "C 완료"]       # 결과는 넘긴 순서 그대로


def test_create_task_runs_concurrently():
    result, sec = timed(main.run_with_tasks(JOBS))
    assert result == ["A 완료", "B 완료", "C 완료"]
    assert sec < 0.45


def test_blocking_sleep_breaks_concurrency():
    _, sec = timed(main.run_blocking(JOBS))
    assert sec >= 0.6                                     # gather 로 묶어도 합계만큼 걸림
