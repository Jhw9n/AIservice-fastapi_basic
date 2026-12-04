# =====================================================================
#  [쓰레드 02] 인자 전달 · 결과 받기 · 클래스 쓰레드 · 데몬  (학생용)
# =====================================================================
#  📚 작업 순서 : TODO 1 → 4
#  ▶ 실행 : python 02_args_result_daemon.py
#  ✅ 완성 기준
#     [1] "안녕, 철수~" 2번
#     [2] 결과: {1: 1, 2: 4, 3: 9, 4: 16, 5: 25}
#     [3] counter-A 55 / counter-B 5050
#     [4] heartbeat 몇 번 출력 후 프로그램이 정상 종료
# =====================================================================
import threading
import time


def greet(name: str, times: int = 1, mark: str = "!") -> None:
    for _ in range(times):
        print(f"  안녕, {name}{mark}")

print("[1] args / kwargs")
# TODO 1: greet("철수", times=2, mark="~") 를 쓰레드로 실행
#   args=("철수",)  ← 값이 1개여도 쉼표! ("철수") 는 튜플이 아니라 그냥 문자열
#   kwargs={"times": 2, "mark": "~"}
print()


def square(n: int, results: dict) -> None:
    time.sleep(0.2)
    results[n] = n * n          # Thread는 return 값을 돌려주지 않으므로 dict에 기록

print("[2] 결과 받기")
results = {}
# TODO 2: n = 1~5 각각 square(n, results)를 쓰레드로 실행 → 모두 start → 모두 join
#   ※ join 전에 results를 출력하면 비어 있을 수 있음!
print(f"  결과: {dict(sorted(results.items()))}\n")


# TODO 3: Thread를 상속한 Counter 클래스 완성
class Counter(threading.Thread):
    def __init__(self, label: str, n: int):
        # ① super().__init__(name=f"counter-{label}")   ← 부모 초기화 필수
        # ② self.n = n, self.total = 0
        pass

    def run(self) -> None:
        # ③ 1부터 self.n까지 self.total에 더하기 (반복마다 time.sleep(0.01))
        #    ※ start()를 호출하면 run()이 새 쓰레드에서 실행됨 (run()을 직접 부르면 X)
        pass

print("[3] 클래스 쓰레드")
# TODO 3-4: Counter("A", 10), Counter("B", 100) 생성 → start → join → name과 total 출력
print()


def heartbeat() -> None:
    n = 0
    while True:
        n += 1
        print(f"  ♥ heartbeat {n}")
        time.sleep(0.3)

print("[4] 데몬 쓰레드")
# TODO 4: heartbeat를 daemon=True 쓰레드로 start → 메인은 time.sleep(1) 후 종료 메시지 출력
#   ⚠️ daemon=True를 빼면 프로그램이 끝나지 않는다 (Ctrl+C로 종료)


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) [2]에서 모든 쓰레드가 results["total"] 같은 "같은 칸"에 값을 더한다면?
#   2) 데몬 쓰레드는 어떤 작업에 쓰면 좋고, 어떤 작업에 쓰면 안 될까? (예: 파일 저장)
# ---------------------------------------------------------------------
