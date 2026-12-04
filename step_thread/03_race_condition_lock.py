# =====================================================================
#  [쓰레드 03] 경쟁 상태(Race Condition)와 Lock  (학생용)
# =====================================================================
#  📌 시나리오: 잔액 100원 통장에서 5명이 동시에 100원씩 출금
#     올바른 결과: 1명만 성공, 잔액 0원
#
#  📚 작업 순서 : TODO 1 → 3
#  ▶ 실행 : python 03_race_condition_lock.py
#  ✅ 완성 기준
#     [1] Lock 없음 : 성공 5명, 잔액 -400원  (잘못된 결과가 나오는 것이 정상!)
#     [2] Lock 사용 : 성공 1명, 잔액 0원
#     [3] counter = 4,000,000
# =====================================================================
import threading
import time


class BankAccount:
    def __init__(self, balance: int):
        self.balance = balance
        self.lock = threading.Lock()

    def withdraw_unsafe(self, amount: int) -> bool:
        # TODO 1: Lock 없이 구현
        #   ① self.balance >= amount 이면
        #   ② time.sleep(0.01)          ← 은행 처리 시간 (이 사이에 다른 쓰레드가 끼어듦)
        #   ③ self.balance -= amount → True 반환
        #   잔액 부족이면 False
        pass

    def withdraw_safe(self, amount: int) -> bool:
        # TODO 2: TODO 1과 같은 코드를 with self.lock: 블록 안에 넣기
        #   with 블록 = 들어갈 때 acquire(), 나올 때 release() (에러가 나도 자동 해제)
        pass


def run(method_name: str) -> None:
    """5명의 고객이 동시에 출금 (완성본 제공)"""
    account = BankAccount(100)
    success = []

    def customer(name: str) -> None:
        if getattr(account, method_name)(100):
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


counter = 0
counter_lock = threading.Lock()

def add_million() -> None:
    global counter
    # TODO 3: 1,000,000번 반복하며 counter += 1  (counter_lock으로 보호)
    pass

print("[3] counter += 1 (Lock으로 보호)")
threads = [threading.Thread(target=add_million) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print(f"  counter = {counter:,} (기대값 4,000,000)")


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) withdraw_unsafe에서 time.sleep(0.01)을 지우면 결과가 어떻게 될까?
#      그렇다면 sleep이 없으면 "안전한" 코드일까?
#   2) TODO 3에서 Lock을 빼고 실행해 보세요. 4,000,000이 나오더라도 Lock이 필요한 이유는?
#   3) Lock을 반복문 바깥(for 전체)에 걸면 결과와 속도는 어떻게 될까?
# ---------------------------------------------------------------------
