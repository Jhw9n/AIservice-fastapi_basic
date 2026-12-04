# =====================================================================
#  [쓰레드 08] 종합 과제 — 한정 수량 주문 처리 시스템  (학생용)
# =====================================================================
#  📝 상황
#    한정판 상품 재고 15개. 주문 20건이 동시에 들어온다.
#    주문 1건 처리(결제 확인)에는 0.1~0.3초가 걸린다.
#
#  📝 요구사항
#    1) ThreadPoolExecutor(max_workers=5)로 20건을 동시에 처리
#    2) 재고 확인 → 차감은 Lock으로 보호 (재고가 음수가 되면 안 됨)
#    3) 각 주문의 결과 (주문번호, "성공"/"품절", 쓰레드이름)를 return 하고
#       as_completed로 모아서 출력
#    4) 성공 수 · 품절 수 · 남은 재고 · 걸린 시간 출력
#    5) use_lock=False 로도 실행해 결과 비교
#    6) (도전) 정확하면서 더 빠르게 만들기 — Lock 안에 무엇을 넣고 무엇을 뺄까?
#
#  ▶ 실행 : python 08_practice_order_system.py
#  ✅ 완성 기준
#     Lock 사용 : 성공 15 · 품절 5 · 남은 재고 0
#     Lock 없음 : 성공이 15보다 많고 재고가 음수
# =====================================================================
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


class Store:
    def __init__(self, stock: int):
        self.stock = stock
        self.lock = threading.Lock()

    def order(self, order_id: int, delay: float, use_lock: bool = True) -> tuple:
        # TODO 1: use_lock이 True면 with self.lock: 안에서, 아니면 그냥 self._process(...) 호출
        pass

    def _process(self, order_id: int, delay: float) -> tuple:
        # TODO 2: ① 재고 확인 → ② time.sleep(delay) → ③ 재고 -1 → (order_id, "성공", 쓰레드이름)
        #         재고가 없으면 (order_id, "품절", 쓰레드이름)
        pass


def run(use_lock: bool) -> None:
    random.seed(42)                       # 매번 같은 결과가 나오도록 고정 (지우지 마세요)
    delays = [random.uniform(0.1, 0.3) for _ in range(20)]
    store = Store(15)

    start = time.perf_counter()
    # TODO 3: ThreadPoolExecutor(max_workers=5)로 주문 1~20을 submit
    #   executor.submit(store.order, i, delays[i - 1], use_lock)
    #   as_completed로 결과를 모아 results 리스트에 저장
    results = []
    sec = time.perf_counter() - start

    # TODO 4: 성공 수 · 품절 수 · 남은 재고(store.stock) · 걸린 시간(sec) 출력


print("[1] Lock 사용")
run(use_lock=True)

print("[2] Lock 없음 (비교용)")
run(use_lock=False)

# TODO 5 (도전): 정확하면서 더 빠른 버전 만들기
#   힌트: 오래 걸리는 time.sleep(결제 확인)까지 Lock 안에 있으면 사실상 한 명씩 처리된다.
#        Lock 안에서는 "재고 확인 + 차감(예약)"만 하고, 결제 확인은 Lock 밖에서 하면?
