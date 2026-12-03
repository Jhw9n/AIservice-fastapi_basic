# =====================================================================
#  [쓰레드 02] 인자 전달 · 결과 받기 · 클래스 쓰레드 · 데몬  (강사용)
# =====================================================================
#  🎯 목표
#    - args / kwargs로 쓰레드 함수에 값을 넘긴다.
#    - Thread는 return 값을 돌려주지 않는다 → 결과를 받는 방법을 익힌다.
#    - Thread를 상속한 클래스로 쓰레드를 만든다.
#    - daemon=True의 의미(메인이 끝나면 함께 종료)를 확인한다.
#
#  ▶ 실행 : python 02_args_result_daemon.py
# =====================================================================
import threading
import time


# ---------------------------------------------------------------------
# [1] args / kwargs
# ---------------------------------------------------------------------
def greet(name: str, times: int = 1, mark: str = "!") -> None:
    for _ in range(times):
        print(f"  안녕, {name}{mark}")

print("[1] args / kwargs")
t = threading.Thread(target=greet, args=("철수",), kwargs={"times": 2, "mark": "~"})
#                                        ↑ 값이 1개여도 튜플이므로 쉼표 필수!
t.start(); t.join()
print()


# ---------------------------------------------------------------------
# [2] 결과 받기 — 쓰레드마다 "자기 칸"에 결과를 적는다
#     (같은 칸을 여러 쓰레드가 고치면 03에서 볼 경쟁 상태가 생김)
# ---------------------------------------------------------------------
def square(n: int, results: dict) -> None:
    time.sleep(0.2)
    results[n] = n * n          # 각 쓰레드는 서로 다른 key에만 기록

print("[2] 결과 받기")
results = {}
threads = [threading.Thread(target=square, args=(n, results)) for n in range(1, 6)]
for t in threads: t.start()
for t in threads: t.join()      # 모두 끝난 뒤에 결과를 읽어야 함
print(f"  결과: {dict(sorted(results.items()))}\n")


# ---------------------------------------------------------------------
# [3] Thread를 상속한 클래스 — run()을 오버라이드
# ---------------------------------------------------------------------
class Counter(threading.Thread):
    def __init__(self, label: str, n: int):
        super().__init__(name=f"counter-{label}")   # 부모 초기화 필수
        self.label = label
        self.n = n
        self.total = 0                              # 결과를 속성에 저장

    def run(self) -> None:                          # start() 하면 run()이 새 쓰레드에서 실행
        for i in range(1, self.n + 1):
            self.total += i
            time.sleep(0.01)

print("[3] 클래스 쓰레드")
c1, c2 = Counter("A", 10), Counter("B", 100)
c1.start(); c2.start()
c1.join(); c2.join()
print(f"  {c1.name}: 1~10 합 = {c1.total}")
print(f"  {c2.name}: 1~100 합 = {c2.total}\n")


# ---------------------------------------------------------------------
# [4] 데몬 쓰레드 — 메인 쓰레드가 끝나면 기다리지 않고 함께 종료
#     (로그 전송, 상태 체크처럼 "끝까지 안 해도 되는" 배경 작업용)
# ---------------------------------------------------------------------
def heartbeat() -> None:
    n = 0
    while True:                    # 무한 반복
        n += 1
        print(f"  ♥ heartbeat {n}")
        time.sleep(0.3)

print("[4] 데몬 쓰레드")
hb = threading.Thread(target=heartbeat, daemon=True, name="heartbeat")
hb.start()
time.sleep(1)                      # 메인이 1초 동안 다른 일을 함
print(f"  메인 종료 — 데몬 쓰레드 살아 있음? {hb.is_alive()} → 프로그램이 끝나면 함께 종료")
# daemon=False 였다면 무한 반복 때문에 프로그램이 영원히 끝나지 않는다!
