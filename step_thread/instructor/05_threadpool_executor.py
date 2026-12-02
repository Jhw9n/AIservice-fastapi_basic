# =====================================================================
#  [쓰레드 05] ThreadPoolExecutor — 쓰레드를 "풀"로 관리하기  (강사용)
# =====================================================================
#  🎯 목표
#    - 쓰레드를 직접 만들지 않고 정해진 개수(max_workers)만큼 재사용한다.
#    - submit → Future → result() 로 결과(return 값)를 바로 받는다.
#    - as_completed / map 의 차이, 예외 처리를 익힌다.
#
#  📌 FastAPI도 def 함수를 이런 "쓰레드 풀"(기본 40개)에서 실행한다 → 실습 07
#
#  ▶ 실행 : python 05_threadpool_executor.py
#  ▶ 예상 결과
#     [1] 작업 10개, max_workers=3 → 4번에 나눠 실행 → 약 2.0초 (0.5초 × 4)
#     [2] as_completed : 끝난 순서대로 출력 (요청 순서와 다름)
#     [3] map          : 요청한 순서대로 출력
#     [4] 예외          : result() 할 때 예외가 다시 발생 → try/except로 처리
# =====================================================================
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def fetch(page: int) -> str:
    """페이지를 가져오는 척 — 페이지마다 걸리는 시간이 다름"""
    time.sleep(0.5 if page != 3 else 1.0)
    return f"page-{page} ({threading.current_thread().name})"


# ---------------------------------------------------------------------
# [1] submit + result — max_workers 만큼만 동시에 실행
# ---------------------------------------------------------------------
print("[1] 작업 10개를 max_workers=3 으로")
start = time.perf_counter()
with ThreadPoolExecutor(max_workers=3, thread_name_prefix="pool") as executor:
    futures = [executor.submit(time.sleep, 0.5) for _ in range(10)]   # 맡기기만 하고 바로 반환
    for f in futures:
        f.result()                                                     # 끝날 때까지 기다리고 결과 받기
print(f"  ⏱ {time.perf_counter() - start:.2f}초  (10개 ÷ 3개씩 = 4회 × 0.5초)\n")


# ---------------------------------------------------------------------
# [2] as_completed — 먼저 끝난 것부터 처리
# ---------------------------------------------------------------------
print("[2] as_completed (끝난 순서)")
with ThreadPoolExecutor(max_workers=5, thread_name_prefix="pool") as executor:
    future_to_page = {executor.submit(fetch, p): p for p in [3, 1, 2, 4, 5]}
    for future in as_completed(future_to_page):
        print(f"  완료: {future.result()}")
print()


# ---------------------------------------------------------------------
# [3] map — 요청한 순서대로 결과
# ---------------------------------------------------------------------
print("[3] map (요청 순서)")
with ThreadPoolExecutor(max_workers=5, thread_name_prefix="pool") as executor:
    for result in executor.map(fetch, [3, 1, 2, 4, 5]):
        print(f"  결과: {result}")
print()


# ---------------------------------------------------------------------
# [4] 예외 처리 — 쓰레드 안의 예외는 result()를 부를 때 다시 발생한다
# ---------------------------------------------------------------------
def risky(n: int) -> int:
    if n == 2:
        raise ValueError(f"{n}번 작업 실패")
    return n * 10

print("[4] 예외 처리")
with ThreadPoolExecutor(max_workers=3) as executor:
    futures = {executor.submit(risky, n): n for n in range(1, 5)}
    for future in as_completed(futures):
        n = futures[future]
        try:
            print(f"  {n}번 성공: {future.result()}")
        except ValueError as e:
            print(f"  {n}번 에러 처리: {e}")
