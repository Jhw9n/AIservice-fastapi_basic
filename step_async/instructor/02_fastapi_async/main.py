# =====================================================================
#  [비동기 02] FastAPI 비동기 엔드포인트 — 마이페이지 API  (강사용)
# =====================================================================
#  🎯 목표
#    - async def 엔드포인트 안에서 await 로 "DB 조회"를 기다린다 (교재 예제).
#    - 한 요청 안에서 독립적인 조회 3개를  순차 await  vs  asyncio.gather 로 비교한다.
#    - 응답에 elapsed(걸린 시간)를 넣어 Postman 에서 차이를 눈으로 확인한다.
#
#  📌 시나리오 : 마이페이지 = 회원 정보 + 주문 목록 + 포인트  (각각 DB 조회 1초)
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ 확인 : GET /                     → 2초 뒤 교재 응답
#           GET /mypage/1/sequential  → elapsed 약 3초
#           GET /mypage/1             → elapsed 약 1초
#  ✅ 검증 : pytest -v   (8개 PASSED)
# =====================================================================
import asyncio
import time

from fastapi import FastAPI, HTTPException

app = FastAPI(title="비동기 02 - FastAPI async")

FETCH_DELAY = 2.0   # 교재 예제의 fetch_data 대기 시간(초)
DB_DELAY = 1.0      # DB 조회 1번에 걸리는 시간(초) — asyncio.sleep 으로 흉내
# ※ 테스트는 이 값을 0.2 등으로 줄여서 빠르게 채점합니다.
#   (함수 안에서 전역 변수를 "호출할 때" 읽기 때문에 바꿔 끼울 수 있음)

# ---------------------------------------------------------------------
# 가짜 DB
# ---------------------------------------------------------------------
FAKE_USERS = {
    1: {"id": 1, "name": "alice", "grade": "VIP"},
    2: {"id": 2, "name": "bob", "grade": "BASIC"},
}
FAKE_ORDERS = {
    1: [{"order_id": 101, "item": "키보드", "price": 59000},
        {"order_id": 102, "item": "마우스", "price": 29000}],
    2: [],
}
FAKE_POINTS = {1: 1200, 2: 0}


# ---------------------------------------------------------------------
# [1] 교재 예제
# ---------------------------------------------------------------------
async def fetch_data():
    await asyncio.sleep(FETCH_DELAY)    # DB 에서 데이터를 가져오는 시간을 흉내
    return {"data": "some_data"}


@app.get("/")
async def read_root():
    # await: fetch_data 가 끝날 때까지 "이 요청"은 기다리지만,
    #        그동안 서버(이벤트 루프)는 다른 사용자의 요청을 처리할 수 있음
    data = await fetch_data()
    return {"message": "Hello, World!", "fetched_data": data}


# ---------------------------------------------------------------------
# [2] 비동기 "DB 조회" 함수 3개 — 서로 독립적 (다른 결과를 기다릴 필요 없음)
# ---------------------------------------------------------------------
async def get_user(user_id: int) -> dict | None:
    await asyncio.sleep(DB_DELAY)       # 실무라면: await session.execute(select(User)...)
    return FAKE_USERS.get(user_id)


async def get_orders(user_id: int) -> list[dict]:
    await asyncio.sleep(DB_DELAY)
    return FAKE_ORDERS.get(user_id, [])


async def get_points(user_id: int) -> int:
    await asyncio.sleep(DB_DELAY)
    return FAKE_POINTS.get(user_id, 0)


# ---------------------------------------------------------------------
# [3] 순차 await — 하나씩 기다림 → 약 3초
# ---------------------------------------------------------------------
@app.get("/mypage/{user_id}/sequential")
async def mypage_sequential(user_id: int):
    start = time.perf_counter()

    user = await get_user(user_id)          # 1초
    if user is None:                        # 회원이 없으면 나머지 조회는 하지 않음 (장점)
        raise HTTPException(status_code=404, detail="User not found")
    orders = await get_orders(user_id)      # +1초
    points = await get_points(user_id)      # +1초

    return {"user": user, "orders": orders, "points": points,
            "elapsed": round(time.perf_counter() - start, 2)}


# ---------------------------------------------------------------------
# [4] asyncio.gather — 3개를 동시에 → 약 1초
# ---------------------------------------------------------------------
@app.get("/mypage/{user_id}")
async def mypage(user_id: int):
    start = time.perf_counter()

    # 결과는 넘긴 순서대로 돌아오므로 그대로 풀어서(unpack) 받으면 됨
    user, orders, points = await asyncio.gather(
        get_user(user_id),
        get_orders(user_id),
        get_points(user_id),
    )
    if user is None:                        # 단점: 없는 회원이어도 3개를 다 조회한 뒤에 알게 됨
        raise HTTPException(status_code=404, detail="User not found")

    return {"user": user, "orders": orders, "points": points,
            "elapsed": round(time.perf_counter() - start, 2)}

# ---------------------------------------------------------------------
# 💡 언제 gather 를 쓰나?
#    - 서로 결과가 필요 없는 조회(회원·주문·포인트) → gather 로 동시에
#    - 앞 결과가 있어야 다음 조회가 가능(회원 → 그 회원의 팀 → 팀의 공지) → 순차 await
# ---------------------------------------------------------------------
