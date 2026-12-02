# =====================================================================
#  [쓰레드 05] ThreadPoolExecutor — 쓰레드를 "풀"로 관리하기  (학생용)
# =====================================================================
#  📚 작업 순서 : TODO 1 → 4
#  ▶ 실행 : python 05_threadpool_executor.py
#  ✅ 완성 기준
#     [1] 약 2.0초 (작업 10개 ÷ 3개씩 = 4회 × 0.5초)
#     [2] page-3이 맨 마지막에 출력 (1초로 가장 오래 걸림)
#     [3] 3, 1, 2, 4, 5 순서 그대로 출력
#     [4] 2번만 "에러 처리", 나머지 성공
# =====================================================================
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def fetch(page: int) -> str:
    """페이지를 가져오는 척 (완성본 제공) — 3번 페이지만 1초"""
    time.sleep(0.5 if page != 3 else 1.0)
    return f"page-{page} ({threading.current_thread().name})"


print("[1] 작업 10개를 max_workers=3 으로")
start = time.perf_counter()
# TODO 1: with ThreadPoolExecutor(max_workers=3, thread_name_prefix="pool") as executor:
#   ① futures = [executor.submit(time.sleep, 0.5) for _ in range(10)]
#      submit = 일을 맡기고 바로 Future(나중에 결과를 받을 표)를 돌려받음
#   ② 모든 future에 대해 f.result() 호출 (끝날 때까지 기다림)
print(f"  ⏱ {time.perf_counter() - start:.2f}초\n")


print("[2] as_completed (끝난 순서)")
# TODO 2: max_workers=5 풀에서 [3, 1, 2, 4, 5] 페이지를 submit
#   future_to_page = {executor.submit(fetch, p): p for p in [3, 1, 2, 4, 5]}
#   for future in as_completed(future_to_page): print(future.result())
print()


print("[3] map (요청 순서)")
# TODO 3: executor.map(fetch, [3, 1, 2, 4, 5]) 결과를 순서대로 출력
print()


def risky(n: int) -> int:
    if n == 2:
        raise ValueError(f"{n}번 작업 실패")
    return n * 10

print("[4] 예외 처리")
# TODO 4: 1~4를 submit → as_completed로 돌면서 future.result()를 try/except ValueError로 감싸기
#   ※ 쓰레드 안에서 난 예외는 result()를 부르는 순간 메인에서 다시 발생한다


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) [1]에서 max_workers를 10으로 바꾸면 몇 초? 1000으로 바꾸면 계속 빨라질까?
#   2) as_completed와 map은 각각 어떤 상황에 쓰면 좋을까?
#   3) FastAPI는 def 엔드포인트를 쓰레드 풀(기본 40개)에서 실행한다.
#      동시 요청이 100개면 나머지 60개는 어떻게 될까?
# ---------------------------------------------------------------------
