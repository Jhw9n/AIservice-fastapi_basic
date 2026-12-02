# =====================================================================
#  [쓰레드 01] 쓰레드 기본 — 만들기 · 시작 · 기다리기  (강사용)
# =====================================================================
#  🎯 목표
#    - threading.Thread로 쓰레드를 만들고 start() / join() 할 수 있다.
#    - 순차 실행과 쓰레드 실행의 시간 차이를 직접 확인한다.
#    - current_thread()로 "지금 어느 쓰레드가 실행 중인지" 볼 수 있다.
#
#  ▶ 실행 : python 01_thread_basic.py
#  ▶ 예상 결과 (시간은 컴퓨터마다 조금 다름)
#     [1] 순차 실행 : 약 3.0초
#     [2] 쓰레드 실행: 약 1.0초
#     [3] join 없이 : 메인이 먼저 끝났다고 출력한 뒤 작업 완료 메시지가 나옴
# =====================================================================
import threading
import time


def download(name: str, seconds: float) -> None:
    """파일을 내려받는 척하는 함수 (time.sleep = 기다리는 작업, I/O 흉내)"""
    t = threading.current_thread()
    print(f"  ▶ {name} 시작   (쓰레드: {t.name})")
    time.sleep(seconds)
    print(f"  ■ {name} 완료   (쓰레드: {t.name})")


# ---------------------------------------------------------------------
# [1] 순차 실행 — 하나가 끝나야 다음 작업 시작
# ---------------------------------------------------------------------
print("[1] 순차 실행")
start = time.perf_counter()
download("파일A", 1)
download("파일B", 1)
download("파일C", 1)
print(f"  ⏱ 걸린 시간: {time.perf_counter() - start:.2f}초\n")


# ---------------------------------------------------------------------
# [2] 쓰레드 실행 — 세 작업을 동시에
# ---------------------------------------------------------------------
print("[2] 쓰레드 실행")
start = time.perf_counter()

threads = []
for name in ["파일A", "파일B", "파일C"]:
    # target = 쓰레드가 실행할 함수, args = 함수에 넘길 인자 (튜플)
    t = threading.Thread(target=download, args=(name, 1), name=f"worker-{name}")
    t.start()               # 쓰레드 시작 (함수 실행을 맡기고 바로 다음 줄로)
    threads.append(t)

for t in threads:
    t.join()                # 이 쓰레드가 끝날 때까지 메인 쓰레드가 기다림

print(f"  ⏱ 걸린 시간: {time.perf_counter() - start:.2f}초")
print(f"  지금 실행 중인 쓰레드: {threading.current_thread().name}\n")


# ---------------------------------------------------------------------
# [3] join()을 빼면? — 메인 쓰레드가 기다리지 않는다
# ---------------------------------------------------------------------
print("[3] join 없이 실행")
t = threading.Thread(target=download, args=("파일D", 0.5), name="worker-D")
t.start()
print("  메인: 할 일 끝! (하지만 worker-D는 아직 일하는 중)")
t.join()   # 다음 출력과 섞이지 않도록 마지막에만 기다림
print("  메인: 이제 정말 끝")
