# =====================================================================
#  [쓰레드 08] 종합 과제 — 한정 수량 주문 처리 시스템  (강사용 정답)
# =====================================================================
#  📝 상황
#    한정판 상품 재고 15개. 주문 20건이 동시에 들어온다.
#    주문 1건 처리(결제 확인)에는 0.1~0.3초가 걸린다.
#
#  📝 요구사항
#    1) ThreadPoolExecutor(max_workers=5)로 20건을 동시에 처리
#    2) 재고 확인 → 차감은 Lock으로 보호 (재고가 음수가 되면 안 됨)
#    3) 각 주문의 결과(성공/품절)를 return 하고 as_completed로 모아 출력
#    4) 마지막에 성공 수 · 품절 수 · 남은 재고 · 걸린 시간 출력
#    5) (확인) Lock을 빼고 실행하면 결과가 어떻게 달라지는지 비교
#
#  ▶ 실행 : python 08_practice_order_system.py
#  ▶ 정답 기준 (실측)
#     [1] Lock 사용 : 성공 15 · 품절 5 · 재고 0  · 약 2.6초  ← 정확하지만 느림 (해설 참고)
#     [2] Lock 없음 : 성공 19 · 품절 1 · 재고 -4 · 약 0.8초  ← 빠르지만 틀림
#     [3] 개선      : 성공 15 · 품절 5 · 재고 0  · 약 0.65초 ← 정확하고 빠름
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
        if use_lock:
            with self.lock:
                return self._process(order_id, delay)
        return self._process(order_id, delay)

    def _process(self, order_id: int, delay: float) -> tuple:
        if self.stock > 0:                 # ① 재고 확인
            time.sleep(delay)              # ② 결제 확인 시간
            self.stock -= 1                # ③ 재고 차감
            return order_id, "성공", threading.current_thread().name
        return order_id, "품절", threading.current_thread().name


def run(use_lock: bool) -> None:
    random.seed(42)                        # 매번 같은 결과가 나오도록 고정
    delays = [random.uniform(0.1, 0.3) for _ in range(20)]
    store = Store(15)

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5, thread_name_prefix="order") as executor:
        futures = [executor.submit(store.order, i, delays[i - 1], use_lock) for i in range(1, 21)]
        results = [f.result() for f in as_completed(futures)]
    sec = time.perf_counter() - start

    ok = [r for r in results if r[1] == "성공"]
    sold_out = [r for r in results if r[1] == "품절"]
    print(f"  성공 {len(ok)}건 · 품절 {len(sold_out)}건 · 남은 재고 {store.stock}개 · ⏱ {sec:.2f}초")
    print(f"  품절된 주문 번호: {sorted(r[0] for r in sold_out)}\n")


print("[1] Lock 사용 (정답)")
run(use_lock=True)

print("[2] Lock 없음 (비교용)")
run(use_lock=False)

# ---------------------------------------------------------------------
# 💡 해설
#   - Lock을 쓰면 with 블록 안(확인 → 대기 → 차감)이 한 번에 한 쓰레드만 실행된다.
#     → 정확하지만, 이 예제처럼 sleep까지 Lock 안에 있으면 사실상 순차 처리라 느려진다.
#   - 개선: "재고 확인 + 차감(예약)"만 Lock 안에서 하고, 오래 걸리는 결제 확인은 Lock 밖에서.
#     (결제가 실패하면 재고를 다시 +1) → 정확하면서도 동시에 처리 → 아래 order_fast 참고
# ---------------------------------------------------------------------
def order_fast(store: Store, order_id: int, delay: float) -> tuple:
    with store.lock:                       # 짧게: 확인 + 예약만
        if store.stock <= 0:
            return order_id, "품절", threading.current_thread().name
        store.stock -= 1
    time.sleep(delay)                      # 오래 걸리는 일은 Lock 밖에서 (동시에 진행)
    return order_id, "성공", threading.current_thread().name


print("[3] 개선 — Lock 안에서는 예약만, 결제 확인은 Lock 밖에서")
random.seed(42)
delays = [random.uniform(0.1, 0.3) for _ in range(20)]
store = Store(15)
start = time.perf_counter()
with ThreadPoolExecutor(max_workers=5) as executor:
    results = list(executor.map(lambda i: order_fast(store, i, delays[i - 1]), range(1, 21)))
ok = sum(1 for r in results if r[1] == "성공")
print(f"  성공 {ok}건 · 품절 {20 - ok}건 · 남은 재고 {store.stock}개 · ⏱ {time.perf_counter() - start:.2f}초")
