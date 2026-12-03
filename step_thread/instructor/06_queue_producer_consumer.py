# =====================================================================
#  [쓰레드 06] Queue — 생산자 · 소비자 패턴  (강사용)
# =====================================================================
#  🎯 목표
#    - queue.Queue는 내부에 Lock이 있어 여러 쓰레드가 안전하게 주고받을 수 있다.
#    - 생산자(주문 접수)가 넣고, 소비자 여러 명(주방)이 꺼내서 처리한다.
#    - task_done() / join() 으로 "모든 일이 처리될 때까지" 기다린다.
#
#  ▶ 실행 : python 06_queue_producer_consumer.py
#  ▶ 예상 결과
#     주문 9개를 요리사 3명이 나눠 처리 → 약 0.9초 (0.3초씩 × 3라운드)
#     처리한 요리사 이름이 섞여서 출력됨
# =====================================================================
import queue
import threading
import time

orders: queue.Queue = queue.Queue()
done_log = []
log_lock = threading.Lock()     # done_log(리스트)를 여러 쓰레드가 고치므로 보호


def cook() -> None:
    """소비자: 큐에서 주문을 꺼내 요리"""
    name = threading.current_thread().name
    while True:
        order = orders.get()             # 큐가 비어 있으면 들어올 때까지 기다림 (블로킹)
        if order is None:                # 종료 신호
            orders.task_done()
            break
        time.sleep(0.3)                  # 요리 시간
        with log_lock:
            done_log.append((order, name))
        print(f"  🍳 {name}: {order} 완료")
        orders.task_done()               # "이 주문 하나 처리 끝" 알림


def take_orders() -> None:
    """생산자: 주문을 큐에 넣음"""
    for i in range(1, 10):
        orders.put(f"주문{i}")
        print(f"  📝 접수: 주문{i}")


start = time.perf_counter()
chefs = [threading.Thread(target=cook, name=f"요리사{i}") for i in range(1, 4)]
for c in chefs: c.start()

take_orders()
orders.join()                    # 넣은 주문이 모두 task_done 될 때까지 대기

for _ in chefs:                  # 요리사 수만큼 종료 신호
    orders.put(None)
for c in chefs: c.join()

print(f"\n  처리한 주문 {len(done_log)}개  ⏱ {time.perf_counter() - start:.2f}초")
by_chef = {}
for order, chef in done_log:
    by_chef.setdefault(chef, []).append(order)
for chef in sorted(by_chef):
    print(f"  {chef}: {by_chef[chef]}")
