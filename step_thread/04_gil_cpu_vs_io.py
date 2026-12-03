# =====================================================================
#  [쓰레드 04] GIL — 쓰레드가 빨라지는 일 vs 안 빨라지는 일  (학생용)
# =====================================================================
#  📚 작업 순서 : TODO 1 → 3
#  ▶ 실행 : python 04_gil_cpu_vs_io.py
#  ✅ 완성 기준 (숫자보다 "비율"을 보세요)
#     I/O : 쓰레드가 약 4배 빠름
#     CPU : 쓰레드는 거의 그대로, 프로세스는 빨라짐 (코어 수에 따라 다름)
# =====================================================================
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def io_task(_: int) -> None:
    # TODO 1: 0.5초 기다리기 (time.sleep)
    pass


def cpu_task(_: int) -> int:
    # TODO 2: 0부터 8,000,000 미만까지 i*i 의 합을 계산해 반환
    pass


def measure(label: str, func, runner: str) -> float:
    start = time.perf_counter()
    if runner == "순차":
        for i in range(4):
            func(i)
    elif runner == "쓰레드":
        # TODO 3-1: ThreadPoolExecutor(max_workers=4)로 func를 range(4)에 map
        #   with ThreadPoolExecutor(max_workers=4) as ex:
        #       list(ex.map(func, range(4)))     ← list()로 감싸야 끝까지 기다림
        pass
    else:
        # TODO 3-2: ProcessPoolExecutor(max_workers=4)로 같은 작업
        pass
    sec = time.perf_counter() - start
    print(f"  {label:<4} {runner:<5}: {sec:.2f}초")
    return sec


# ⚠️ Windows에서 ProcessPoolExecutor를 쓰려면 반드시 이 블록 안에서 실행 (지우지 마세요)
if __name__ == "__main__":
    print("[1] I/O 작업")
    a = measure("I/O", io_task, "순차")
    b = measure("I/O", io_task, "쓰레드")
    print(f"  → 쓰레드가 {a / b:.1f}배 빠름\n")

    print("[2] CPU 작업")
    a = measure("CPU", cpu_task, "순차")
    b = measure("CPU", cpu_task, "쓰레드")
    c = measure("CPU", cpu_task, "프로세스")
    print(f"  → 쓰레드 {a / b:.1f}배 / 프로세스 {a / c:.1f}배")


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 웹 서버가 DB 응답을 기다리는 일은 I/O 작업일까 CPU 작업일까?
#      → 그래서 FastAPI가 def 함수를 쓰레드로 실행하는 것이 효과가 있을까?
#   2) if __name__ == "__main__": 을 지우고 Windows에서 실행하면 어떻게 될까?
# ---------------------------------------------------------------------
