# =====================================================================
#  [쓰레드 03] 경쟁 상태(Race Condition)와 Lock  (강사용)
# =====================================================================
#  🎯 목표
#    - 여러 쓰레드가 같은 데이터를 "확인 → 수정" 할 때 생기는 문제를 직접 본다.
#    - threading.Lock으로 한 번에 한 쓰레드만 들어가게 만든다.
#
#  📌 시나리오: 잔액 100원 통장에서 5명이 동시에 100원씩 출금
#     올바른 결과: 1명만 성공, 잔액 0원
#
#  ▶ 실행 : python 03_race_condition_lock.py
#  ▶ 예상 결과
#     [1] Lock 없음 : 성공 5명, 잔액 -400원   ← 있을 수 없는 결과!
#     [2] Lock 사용 : 성공 1명, 잔액 0원
# =====================================================================
import threading
import time


class BankAccount:
    def __init__(self, balance: int):
        self.balance = balance
        self.lock = threading.Lock()

    # -----------------------------------------------------------------
    # [1] Lock 없음 — "확인"과 "수정" 사이에 다른 쓰레드가 끼어든다
    # -----------------------------------------------------------------
    def withdraw_unsafe(self, amount: int) -> bool:
        if self.balance >= amount:        # ① 잔액 확인 (5명 모두 100원을 봄)
            time.sleep(0.01)              # ② 은행 서버 처리 시간 (이 사이에 다른 쓰레드 실행)
            self.balance -= amount        # ③ 출금 (5명 모두 출금)
            return True
        return False

    # -----------------------------------------------------------------
    # [2] Lock 사용 — with 블록 안은 한 번에 한 쓰레드만
    # -----------------------------------------------------------------
    def withdraw_safe(self, amount: int) -> bool:
        with self.lock:                   # 들어갈 때 acquire(), 나올 때 release() (에러가 나도)
            if self.balance >= amount:
                time.sleep(0.01)
                self.balance -= amount
                return True
            return False


def run(method_name: str) -> None:
    account = BankAccount(100)
    success = []

    def customer(name: str) -> None:
        ok = getattr(account, method_name)(100)
        if ok:
            success.append(name)

    threads = [threading.Thread(target=customer, args=(f"고객{i}",)) for i in range(1, 6)]
    for t in threads: t.start()
    for t in threads: t.join()
    print(f"  출금 성공: {len(success)}명 {success}")
    print(f"  최종 잔액: {account.balance}원\n")


print("[1] Lock 없음 (withdraw_unsafe)")
run("withdraw_unsafe")

print("[2] Lock 사용 (withdraw_safe)")
run("withdraw_safe")


# ---------------------------------------------------------------------
# [3] 참고 — counter += 1 은 안전할까?
# ---------------------------------------------------------------------
#  최신 파이썬(3.10+)에서 아래 코드를 돌려 보면 대부분 정확히 4,000,000이 나온다.
#  하지만 이것은 "우연히 쓰레드가 그 사이에 바뀌지 않았을 뿐" 언어가 보장하는 동작이 아니다.
#  (버전·실행 환경, GIL 없는 파이썬 3.13t 등에서는 깨질 수 있음)
#  → 여러 쓰레드가 같은 값을 "읽고 → 계산하고 → 쓰는" 코드는 항상 Lock으로 보호한다.
counter = 0
counter_lock = threading.Lock()

def add_million() -> None:
    global counter
    for _ in range(1_000_000):
        with counter_lock:           # 보호하면 버전과 상관없이 항상 정확
            counter += 1

print("[3] counter += 1 (Lock으로 보호)")
start = time.perf_counter()
threads = [threading.Thread(target=add_million) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print(f"  counter = {counter:,} (기대값 4,000,000)  ⏱ {time.perf_counter() - start:.2f}초")
print("  ※ Lock은 안전하지만 느려진다 → 꼭 필요한 부분만 짧게 감싼다")
