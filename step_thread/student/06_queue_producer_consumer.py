# =====================================================================
#  [쓰레드 06] Queue — 생산자 · 소비자 패턴  (학생용)
# =====================================================================
#  📌 주문 접수(생산자 1명)가 큐에 넣고, 요리사(소비자 3명)가 꺼내서 처리
#
#  📚 작업 순서 : TODO 1 → 4
#  ▶ 실행 : python 06_queue_producer_consumer.py
#  ✅ 완성 기준 : 주문 9개 처리 · 약 0.9초 · 요리사 3명이 3개씩 나눠 처리
# =====================================================================
import queue
import threading
import time

orders: queue.Queue = queue.Queue()     # 내부에 Lock이 있어 여러 쓰레드가 안전하게 사용
done_log = []
log_lock = threading.Lock()


def cook() -> None:
    """소비자"""
    name = threading.current_thread().name
    while True:
        # TODO 1:
        #   ① order = orders.get()          ← 비어 있으면 들어올 때까지 기다림
        #   ② order가 None이면 (종료 신호) orders.task_done() 후 break
        #   ③ time.sleep(0.3)               ← 요리 시간
        #   ④ with log_lock: done_log.append((order, name))
        #   ⑤ print(f"  🍳 {name}: {order} 완료")
        #   ⑥ orders.task_done()            ← "하나 처리 끝" 알림 (빠뜨리면 join이 영원히 대기!)
        break   # ← TODO 1을 작성한 뒤 이 줄을 지우세요


def take_orders() -> None:
    """생산자"""
    # TODO 2: "주문1" ~ "주문9" 를 orders.put() 으로 넣고 접수 메시지 출력
    pass


start = time.perf_counter()
# TODO 3: 요리사 쓰레드 3개 생성 (name="요리사1"~"요리사3") 후 start
chefs = []

take_orders()
# TODO 4:
#   ① orders.join()                       ← 넣은 주문이 모두 task_done 될 때까지 대기
#   ② 요리사 수만큼 orders.put(None)       ← 종료 신호
#   ③ 모든 요리사 join()

print(f"\n  처리한 주문 {len(done_log)}개  ⏱ {time.perf_counter() - start:.2f}초")


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) ⑥ task_done()을 빠뜨리면 어떻게 될까?
#   2) 종료 신호(None)를 요리사 수보다 적게 넣으면?
#   3) FastAPI의 쓰레드 풀도 내부적으로 "일을 넣고 → 일꾼이 꺼내 가는" 구조다.
#      ThreadPoolExecutor와 이 예제의 공통점은?
# ---------------------------------------------------------------------
