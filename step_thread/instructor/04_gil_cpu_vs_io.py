# =====================================================================
#  [쓰레드 04] GIL — 쓰레드가 빨라지는 일 vs 안 빨라지는 일  (강사용)
# =====================================================================
#  🎯 목표
#    - I/O 작업(기다리는 일)은 쓰레드로 빨라지고,
#      CPU 작업(계산하는 일)은 쓰레드로 빨라지지 않는 것을 측정한다.
#    - 이유: GIL(Global Interpreter Lock) — 파이썬 코드는 한 순간에 한 쓰레드만 실행
#    - CPU 작업을 병렬로 하려면 프로세스(ProcessPoolExecutor)를 쓴다.
#
#  ▶ 실행 : python 04_gil_cpu_vs_io.py
#  ▶ 예상 결과 (CPU 성능에 따라 숫자는 다름, "비율"을 보세요)
#     I/O  : 순차 약 2.0초 → 쓰레드 약 0.5초   (약 4배 빠름)
#     CPU  : 순차 X초      → 쓰레드 약 X초     (거의 같음, 오히려 조금 느릴 수도)
#            프로세스 → 빨라짐 (코어가 많을수록 더. 2코어면 최대 약 2배)
#     ※ 프로세스는 시작 비용이 있어서 작업이 너무 작으면 오히려 느릴 수 있다
# =====================================================================
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def io_task(_: int) -> None:
    time.sleep(0.5)                       # 기다리는 동안 GIL을 내려놓음 → 다른 쓰레드 실행 가능


def cpu_task(_: int) -> int:
    return sum(i * i for i in range(8_000_000))   # 계속 계산 → GIL을 붙잡고 있음


def measure(label: str, func, runner: str) -> float:
    start = time.perf_counter()
    if runner == "순차":
        for i in range(4):
            func(i)
    elif runner == "쓰레드":
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(func, range(4)))
    else:
        with ProcessPoolExecutor(max_workers=4) as ex:
            list(ex.map(func, range(4)))
    sec = time.perf_counter() - start
    print(f"  {label:<4} {runner:<5}: {sec:.2f}초")
    return sec


# ⚠️ Windows에서 ProcessPoolExecutor를 쓰려면 반드시 이 블록 안에서 실행해야 한다
#    (새 프로세스가 이 파일을 다시 import 할 때 무한 생성되는 것을 막음)
if __name__ == "__main__":
    print("[1] I/O 작업 (time.sleep 0.5초 × 4개)")
    a = measure("I/O", io_task, "순차")
    b = measure("I/O", io_task, "쓰레드")
    print(f"  → 쓰레드가 {a / b:.1f}배 빠름\n")

    print("[2] CPU 작업 (제곱합 계산 × 4개)")
    a = measure("CPU", cpu_task, "순차")
    b = measure("CPU", cpu_task, "쓰레드")
    c = measure("CPU", cpu_task, "프로세스")
    print(f"  → 쓰레드 {a / b:.1f}배 / 프로세스 {a / c:.1f}배")
    print("  ※ 쓰레드는 GIL 때문에 거의 그대로, 프로세스는 CPU 코어를 나눠 써서 빨라짐")
