# =====================================================================
#  [실무 과제] 상품 재고 관리 v1 (학생용) — main.py 한 파일 + HTML 템플릿
# =====================================================================
#  회원 관리 v1에서 배운 패턴을 "상품 재고 관리"에 그대로 적용하는 과제입니다.
#
#  🎯 기능: 상품 등록 / 목록·검색 / 상세 / 가격 수정 / 입고 / 출고 / 삭제
#           - DB  : MySQL + PyMySQL (SQL 직접 작성)
#           - 화면 : templates/ 폴더의 HTML (완성본 제공 — 수정 불필요)
#           - API : /api/products (Postman으로 테스트)
#
#  📋 업무 규칙 (반드시 지킬 것)
#    1. 상품 코드는 "영문 대문자 2자-숫자 4자리" (예: KB-0001), 중복 불가 → 409
#    2. 가격 0 ~ 10,000,000원 / 초기 재고 0 ~ 100,000개 / 입출고 수량 1 ~ 10,000개
#    3. 출고 수량이 현재 재고보다 많으면 출고 불가 → 400
#    4. 재고가 남아 있는 상품은 삭제 불가 → 400
#    5. 현재와 같은 가격으로는 수정 불가 → 400
#    6. 없는 상품 → 404
#
#  🆕 회원 관리 v1에 없던 새 개념
#    - Jinja2 사용자 정의 필터 (STEP 3)        - LIKE 검색 + 쿼리 파라미터 (STEP 5, 7)
#    - UPDATE ... SET stock = stock - %s       - cur.rowcount (STEP 5)
#    - 폼 숫자값은 문자열 → Pydantic이 int로 변환 (STEP 8)
#    - 경로 선언 순서 (/products/new vs /products/{product_id}) (STEP 8)
#
#  📚 작업 순서 (STEP 번호 순서대로!)
#    STEP 0. 준비      : pip install -r requirements.txt / MySQL 서버 실행 확인
#    STEP 1. DB 접속 정보 → get_connection()
#    STEP 2. product 테이블 SQL → init_db() → 서버 실행해서 테이블 생성 확인
#    STEP 3. 화면 표시용 함수 2개
#    STEP 4. 상품 코드 정규식 + Pydantic 모델 4개
#    STEP 5. DB 함수 7개 (SQL)
#    STEP 6. 업무 로직 함수 6개
#    STEP 7. JSON API 7개 → Postman 테스트 + MySQL에서 데이터 확인
#    STEP 8. HTML 화면 → 브라우저 테스트
#
#  ✅ 중간 점검
#    - STEP 2 후 : uvicorn main:app --reload → Workbench에서 DESC product;
#    - STEP 7 후 : Postman으로 /api/products 테스트 → SELECT * FROM product;
#    - STEP 8 후 : http://127.0.0.1:8000/ 에서 등록 → 검색 → 상세 → 입고·출고 → 삭제
#
#  ▶ 실행 : uvicorn main:app --reload
# =====================================================================

from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

import pymysql
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, ValidationError


# ---------------------------------------------------------------------
# STEP 1. DB 접속 정보  (회원 관리 v1과 동일)
# ---------------------------------------------------------------------
# TODO 1-1: host / port / user / password / database("fastapi_db") / charset / cursorclass
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "mysql1234",
    "database": "fastapi_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}


def get_connection():
    # TODO 1-2: pymysql.connect(**DB_CONFIG) 반환
    return pymysql.connect(**DB_CONFIG)

# ---------------------------------------------------------------------
# STEP 2. product 테이블 만들기 (서버 시작 시 자동 실행)
# ---------------------------------------------------------------------
# TODO 2-1: product 테이블 생성 SQL을 완성하세요. (CREATE TABLE IF NOT EXISTS product (...))
#   컬럼        타입            조건
#   id          INT             AUTO_INCREMENT PRIMARY KEY
#   code        VARCHAR(7)      NOT NULL UNIQUE          ← "KB-0001" = 7자, 중복 등록 방지
#   name        VARCHAR(100)    NOT NULL
#   price       INT             NOT NULL                 ← 원 단위 정수
#   stock       INT             NOT NULL DEFAULT 0       ← 값을 안 넣으면 0
#   created_at  DATETIME        DEFAULT CURRENT_TIMESTAMP
#   updated_at  DATETIME        DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
CREATE_PRODUCT_TABLE = """
id INT AUTO_INCREMENT PRIMARY KEY,
code VARCHAR(7) NOT NULL UNIQUE,
name VARCHAR(100) NOT NULL,
price INT NOT NULL,
stock INT NOT NULL DEFAULT 0,
created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
"""


def init_db():
    # TODO 2-2: 회원 관리 v1의 init_db()와 같은 방식
    #   ① database를 뺀 설정으로 접속 → CREATE DATABASE IF NOT EXISTS fastapi_db ... → commit
    config_without_db = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    with pymysql.connect(**config_without_db) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE DATABASE IF NOT EXISTS fastapi_db CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
        conn.commit()
    
    #   ② get_connection()으로 접속 → CREATE_PRODUCT_TABLE 실행 → commit
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"CREATE TABLE IF NOT EXISTS product ({CREATE_PRODUCT_TABLE})")
        conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="상품 재고 관리 v1", lifespan=lifespan)
templates = Jinja2Templates(directory="templates")


# ---------------------------------------------------------------------
# STEP 3. 화면 표시용 함수 (Jinja2 필터)
# ---------------------------------------------------------------------
#  📌 필터 : 템플릿에서 {{ 값|필터이름 }} 으로 값을 가공해서 출력
#     templates.env.filters["won"] = format_won  로 등록하면
#     {{ p.price|won }}  →  format_won(p.price) 결과가 출력됩니다.
# ---------------------------------------------------------------------
LOW_STOCK = 10   # 이 수량 미만이면 "부족"


def format_won(value: int) -> str:
    # TODO 3-1: 1500 → "1,500원"
    #   f-string의 천 단위 콤마 서식 :,  →  f"{value:,}원"
    return f"{value:,}원"


def stock_status(stock: int) -> str:
    # TODO 3-2: 재고 상태 문자열 반환
    #   stock <= 0          → "품절"
    #   stock < LOW_STOCK   → "부족"
    #   그 외               → "정상"
    if stock <= 0:
        return "품절"
    elif stock < LOW_STOCK:
        return "부족"
    else:
        return "정상"


# 템플릿에서 {{ p.price|won }}, {{ p.stock|stock_status }} 로 사용 (완성본 제공)
templates.env.filters["won"] = format_won
templates.env.filters["stock_status"] = stock_status


# ---------------------------------------------------------------------
# STEP 4. 상품 코드 정규식 + Pydantic 모델
# ---------------------------------------------------------------------
# TODO 4-0: 상품 코드 정규식 — 영문 대문자 2자 + 하이픈 + 숫자 4자리 (예: KB-0001)
#   [A-Z]{2} : 대문자 2개    -  : 하이픈 그대로    \d{4} : 숫자 4개
#   ^ 시작, $ 끝을 꼭 붙이세요. 하이픈(-) 빠뜨리지 않기!
CODE_PATTERN = r"^[A-Z]{2}-\d{4}$"

class ProductCreate(BaseModel):
    # TODO 4-1: 상품 등록 요청 모델
    #   code  : str, 필수, CODE_PATTERN                 Field(..., pattern=CODE_PATTERN)
    #   name  : str, 필수, 1~100자
    #   price : int, 필수, 0 ~ 10,000,000              Field(..., ge=0, le=10_000_000)
    #   stock : int, 선택(기본값 0), 0 ~ 100,000        Field(0, ge=0, le=100_000)
    #           ※ Field의 첫 번째 값이 ... 이면 필수, 0 이면 기본값 0
    code: str = Field(..., pattern=CODE_PATTERN)
    name: str = Field(..., min_length=1, max_length=100)
    price: int = Field(..., ge=0, le=10_000_000)
    stock: int = Field(0, ge=0, le=100_000)


class ProductOut(BaseModel):
    # TODO 4-2: 응답 모델 — id, code, name, price, stock (int/str), created_at, updated_at (datetime)
    id: int
    code: str
    name: str
    price: int
    stock: int
    created_at: datetime
    updated_at: datetime


class PriceUpdate(BaseModel):
    # TODO 4-3: price — int, 필수, 0 ~ 10,000,000
    price: int = Field(..., ge=0, le=10_000_000)


class StockChange(BaseModel):
    # TODO 4-4: quantity — int, 필수, 1 ~ 10,000   (입고·출고 공통)
    quantity: int = Field(..., ge=1, le=10_000)


# ---------------------------------------------------------------------
# STEP 5. DB 함수 (SQL 직접 작성)
# ---------------------------------------------------------------------
#  📌 공통 패턴 (회원 관리 v1과 동일)
#    with get_connection() as conn:
#        with conn.cursor() as cur:
#            cur.execute("SQL ... %s", (값,))
#        conn.commit()                      ← INSERT/UPDATE/DELETE만
#
#  📌 SELECT 컬럼 목록은 아래 상수를 f-string으로 사용하세요.
#     cur.execute(f"SELECT {SELECT_COLUMNS} FROM product WHERE id = %s", (product_id,))
# ---------------------------------------------------------------------
SELECT_COLUMNS = "id, code, name, price, stock, created_at, updated_at"


def db_create_product(code: str, name: str, price: int, stock: int) -> int:
    # TODO 5-1: INSERT INTO product (code, name, price, stock) VALUES (%s, %s, %s, %s)
    #   cur.lastrowid 저장 → commit → id 반환
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO product (code, name, price, stock) VALUES (%s, %s, %s, %s)",
                (code, name, price, stock)
            )
            new_id = cur.lastrowid
        conn.commit()
    return new_id


def db_get_products(keyword: str = "") -> list:
    # TODO 5-2: 상품명 또는 코드에 keyword가 포함된 상품 목록 (최신순)
    #   like = f"%{keyword}%"            ← keyword가 ""이면 "%%" → 전체 조회
    #   SELECT ... FROM product WHERE name LIKE %s OR code LIKE %s ORDER BY id DESC
    #   값 튜플 : (like, like)   → cur.fetchall() 반환
    #   ⚠️ "%" 기호를 SQL 문자열에 직접 넣지 말고, 값(like)에 붙여서 %s로 전달!
    with get_connection() as conn:
        with conn.cursor() as cur:
            like = f"%{keyword}%"
            cur.execute(
                f"SELECT {SELECT_COLUMNS} FROM product WHERE name LIKE %s OR code LIKE %s ORDER BY id DESC",
                (like, like)
            )
            products = cur.fetchall()
    return products


def db_get_product(product_id: int):
    # TODO 5-3: SELECT ... WHERE id = %s → cur.fetchone() 반환 (없으면 None)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {SELECT_COLUMNS} FROM product WHERE id = %s", (product_id,))
            product = cur.fetchone()
    return product


def db_update_price(product_id: int, price: int) -> None:
    # TODO 5-4: UPDATE product SET price = %s WHERE id = %s → commit
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE product SET price = %s WHERE id = %s", (price, product_id))
        conn.commit()


def db_increase_stock(product_id: int, quantity: int) -> None:
    # TODO 5-5: 입고 — 현재 값에 더하기
    #   UPDATE product SET stock = stock + %s WHERE id = %s → commit
    #   ※ 파이썬에서 재고를 읽어 더한 뒤 저장하지 말고, SQL 안에서 계산합니다.
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE product SET stock = stock + %s WHERE id = %s", (quantity, product_id))
        conn.commit()


def db_decrease_stock(product_id: int, quantity: int) -> int:
    # TODO 5-6: 출고 — "재고가 충분할 때만" 빼기
    #   UPDATE product SET stock = stock - %s WHERE id = %s AND stock >= %s
    #   값 튜플 : (quantity, product_id, quantity)
    #   count = cur.rowcount   ← 실제로 바뀐 행 수 (재고 부족이면 조건 불만족 → 0)
    #   commit → count 반환
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE product SET stock = stock - %s WHERE id = %s AND stock >= %s", (quantity, product_id, quantity))
            count = cur.rowcount
        conn.commit()
    return count


def db_delete_product(product_id: int) -> None:
    # TODO 5-7: DELETE FROM product WHERE id = %s → commit
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM product WHERE id = %s", (product_id,))
        conn.commit()


# ---------------------------------------------------------------------
# STEP 6. 업무 로직 (API와 HTML 화면이 함께 사용)
#   문제가 있으면 raise HTTPException(status_code=..., detail="...")
# ---------------------------------------------------------------------
def create_product(data: ProductCreate) -> int:
    # TODO 6-1: 상품 등록
    #   try: db_create_product(...) 결과(id) 반환
    #   except pymysql.err.IntegrityError:   ← code UNIQUE 위반
    #       409, "이미 등록된 상품 코드입니다."
    try:
        new_id = db_create_product(data.code, data.name, data.price, data.stock)
        return new_id
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=409, detail="이미 등록된 상품 코드입니다.")


def get_product_or_404(product_id: int) -> dict:
    # TODO 6-2: db_get_product → None이면 404 "상품을 찾을 수 없습니다." → 아니면 product 반환
    product = db_get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="상품을 찾을 수 없습니다.")
    return product


def change_price(product_id: int, price: int) -> None:
    # TODO 6-3: 가격 변경
    #   ① product = get_product_or_404(product_id)
    #   ② product["price"] == price → 400, "현재 가격과 같습니다."
    #   ③ db_update_price(...)
    product = get_product_or_404(product_id)
    if product["price"] == price:
        raise HTTPException(status_code=400, detail="현재 가격과 같습니다.")
    db_update_price(product_id, price)


def stock_in(product_id: int, quantity: int) -> None:
    # TODO 6-4: 입고 — get_product_or_404() 로 존재 확인 → db_increase_stock()
    get_product_or_404(product_id)
    db_increase_stock(product_id, quantity)


def stock_out(product_id: int, quantity: int) -> None:
    # TODO 6-5: 출고
    #   ① product = get_product_or_404(product_id)
    #   ② db_decrease_stock(...) 결과가 0 이면
    #        400, f"재고가 부족합니다. (현재 재고: {product['stock']}개)"
    product = get_product_or_404(product_id)
    if db_decrease_stock(product_id, quantity) == 0:
        raise HTTPException(status_code=400, detail=f"재고가 부족합니다. (현재 재고: {product['stock']}개)")


def delete_product(product_id: int) -> None:
    # TODO 6-6: 삭제
    #   ① product = get_product_or_404(product_id)
    #   ② product["stock"] > 0 → 400, "재고가 남아 있는 상품은 삭제할 수 없습니다."
    #   ③ db_delete_product(...)
    product = get_product_or_404(product_id)
    if product["stock"] > 0:
        raise HTTPException(status_code=400, detail="재고가 남아 있는 상품은 삭제할 수 없습니다.")
    db_delete_product(product_id)


# =====================================================================
# STEP 7. JSON API (Postman으로 테스트)
# =====================================================================
#  | 기능      | 메서드 | 주소                                  | 요청 바디      | 성공 응답
#  | 등록      | POST   | /api/products                         | ProductCreate  | 201 + ProductOut
#  | 목록·검색 | GET    | /api/products?q=키보드                | -              | 200 + List[ProductOut]
#  | 상세      | GET    | /api/products/{product_id}            | -              | 200 + ProductOut / 404
#  | 가격 수정 | PUT    | /api/products/{product_id}/price      | PriceUpdate    | 200 + ProductOut
#  | 입고      | POST   | /api/products/{product_id}/stock-in   | StockChange    | 200 + ProductOut
#  | 출고      | POST   | /api/products/{product_id}/stock-out  | StockChange    | 200 + ProductOut
#  | 삭제      | DELETE | /api/products/{product_id}            | -              | 200 + {"message": ...}
#
#  📌 수정·입고·출고 후에는 db_get_product(product_id)로 "바뀐 상품"을 다시 조회해 반환
#  📌 q: str = "" 처럼 경로에 없는 매개변수 = 쿼리 파라미터 (?q=...)
# =====================================================================
@app.post("/api/products", response_model=ProductOut, status_code=201)
def api_create_product(body: ProductCreate):
    # TODO 7-1: new_id = create_product(body) → db_get_product(new_id) 반환
    new_id = create_product(body)
    return db_get_product(new_id)


@app.get("/api/products", response_model=List[ProductOut])
def api_get_products(q: str = ""):
    # TODO 7-2: db_get_products(q) 반환
    db_products = db_get_products(q)
    return db_products


@app.get("/api/products/{product_id}", response_model=ProductOut)
def api_get_product(product_id: int):
    # TODO 7-3: get_product_or_404(product_id) 반환
    return get_product_or_404(product_id)


@app.put("/api/products/{product_id}/price", response_model=ProductOut)
def api_change_price(product_id: int, body: PriceUpdate):
    # TODO 7-4: change_price(...) → db_get_product(product_id) 반환
    change_price(product_id, body.price)
    return db_get_product(product_id)


@app.post("/api/products/{product_id}/stock-in", response_model=ProductOut)
def api_stock_in(product_id: int, body: StockChange):
    # TODO 7-5: stock_in(...) → db_get_product(product_id) 반환
    stock_in(product_id, body.quantity)
    return db_get_product(product_id)


@app.post("/api/products/{product_id}/stock-out", response_model=ProductOut)
def api_stock_out(product_id: int, body: StockChange):
    # TODO 7-6: stock_out(...) → db_get_product(product_id) 반환
    stock_out(product_id, body.quantity)
    return db_get_product(product_id)


@app.delete("/api/products/{product_id}")
def api_delete_product(product_id: int):
    # TODO 7-7: delete_product(...) → {"message": "상품이 삭제되었습니다."}
    delete_product(product_id)
    return {"message": "상품이 삭제되었습니다."}


# =====================================================================
# STEP 8. HTML 화면
# =====================================================================
#  📌 회원 관리 v1 STEP 8과 같은 패턴 : Form(...) / ValidationError / HTTPException / 303 PRG
#  📌 폼으로 들어오는 값은 "모두 문자열"입니다.
#     price: str = Form(...) 로 받고 → PriceUpdate(price=price) 를 만들면
#     Pydantic이 "1500" → 1500 으로 변환하고, "abc"면 ValidationError를 냅니다.
#  📌 템플릿에 넘기는 값
#     index.html  : products(목록), q(검색어), msg
#     new.html    : error, form({"code":..., "name":..., "price":..., "stock":...} 입력값 유지용)
#     detail.html : product, msg, error
#  ⚠️ 경로 순서 : @app.get("/products/new") 가 @app.get("/products/{product_id}") 보다
#               "먼저" 선언되어야 합니다. (순서가 바뀌면 "new"를 숫자로 바꾸려다 422)
# =====================================================================
MESSAGES = {
    "created": "상품이 등록되었습니다.",
    "deleted": "상품이 삭제되었습니다.",
    "price": "가격이 변경되었습니다.",
    "stock_in": "입고 처리되었습니다.",
    "stock_out": "출고 처리되었습니다.",
}

FIELD_ERRORS = {
    "code": "상품 코드는 KB-0001 형식(영문 대문자 2자-숫자 4자리)으로 입력하세요.",
    "name": "상품명은 1~100자로 입력하세요.",
    "price": "가격은 0 ~ 10,000,000 사이 숫자로 입력하세요.",
    "stock": "재고는 0 ~ 100,000 사이 숫자로 입력하세요.",
    "quantity": "수량은 1 ~ 10,000 사이 숫자로 입력하세요.",
}


def validation_message(e: ValidationError) -> str:
    """Pydantic 검증 에러 → 화면에 보여줄 한글 메시지 (완성본 제공)"""
    field = e.errors()[0]["loc"][0]
    return FIELD_ERRORS.get(field, "입력값을 확인하세요.")


@app.get("/")
def page_index(request: Request, q: str = "", msg: str = ""):
    # TODO 8-1: 상품 목록 화면
    #   templates.TemplateResponse(request, "index.html",
    #       {"products": db_get_products(q), "q": q, "msg": MESSAGES.get(msg, "")})
    return templates.TemplateResponse(request, "index.html", {"products": db_get_products(q), "q": q, "msg": MESSAGES.get(msg, "")})


@app.get("/products/new")
def page_new_form(request: Request):
    # TODO 8-2: 상품 등록 폼 — new.html, {"error": "", "form": {}}
    return templates.TemplateResponse(request, "new.html", {"error": "", "form": {}})


@app.post("/products/new")
def page_create(
    request: Request,
    code: str = Form(...),
    name: str = Form(...),
    price: str = Form(...),
    stock: str = Form("0"),
):
    # TODO 8-3: 상품 등록 처리
    #   ① form = {"code": code, "name": name, "price": price, "stock": stock}   ← 입력값 유지용
    #   ② try: create_product(ProductCreate(code=..., name=..., price=..., stock=...))
    #   ③ except ValidationError as e → new.html, error=validation_message(e), status_code=400
    #   ④ except HTTPException as e   → new.html, error=e.detail, status_code=e.status_code (409)
    #   ⑤ 성공: RedirectResponse("/?msg=created", status_code=303)
    form = {"code": code, "name": name, "price": price, "stock": stock}
    try:
        create_product(ProductCreate(code=code, name=name, price=price, stock=stock))
    except ValidationError as e:
        return templates.TemplateResponse(request, "new.html",
            {"error": validation_message(e), "form": form}, status_code=400)
    except HTTPException as e:
        return templates.TemplateResponse(request, "new.html",
            {"error": e.detail, "form": form}, status_code=e.status_code)
    return RedirectResponse("/?msg=created", status_code=303)


def render_detail(request: Request, product_id: int, msg: str = "", error: str = "", status_code: int = 200):
    # TODO 8-4: 상품 상세 화면 공통 함수
    #   ① product = get_product_or_404(product_id)
    #   ② detail.html, {"product": product, "msg": msg, "error": error}, status_code=status_code
    product = get_product_or_404(product_id)
    return templates.TemplateResponse(request, "detail.html",
        {"product": product, "msg": msg, "error": error}, status_code=status_code)


@app.get("/products/{product_id}")
def page_detail(request: Request, product_id: int, msg: str = ""):
    # TODO 8-5: render_detail(request, product_id, msg=MESSAGES.get(msg, "")) 반환
    return render_detail(request, product_id, msg=MESSAGES.get(msg, ""))


@app.post("/products/{product_id}/price")
def page_change_price(request: Request, product_id: int, price: str = Form(...)):
    # TODO 8-6: 가격 수정 처리 — 아래 page_stock_in(예시)을 참고하세요.
    #   ① try: body = PriceUpdate(price=price) → change_price(product_id, body.price)
    #   ② except ValidationError → render_detail(..., error=validation_message(e), status_code=400)
    #   ③ except HTTPException as e:
    #        404면 그대로 raise / 아니면 render_detail(..., error=e.detail, status_code=e.status_code)
    #   ④ 성공: RedirectResponse(f"/products/{product_id}?msg=price", status_code=303)
    try:
        body = PriceUpdate(price=price)
        change_price(product_id, body.price)
    except ValidationError as e:
        return render_detail(request, product_id, error=validation_message(e), status_code=400)
    except HTTPException as e:
        if e.status_code == 404:
            raise
        return render_detail(request, product_id, error=e.detail, status_code=e.status_code)
    return RedirectResponse(f"/products/{product_id}?msg=price", status_code=303)


# ✅ 예시 (완성본 제공) — 입고 처리
#    입고는 404 말고는 업무 에러가 없어서 HTTPException을 따로 잡지 않습니다.
#    (404는 잡지 않으면 FastAPI가 그대로 404 응답)
@app.post("/products/{product_id}/stock-in")
def page_stock_in(request: Request, product_id: int, quantity: str = Form(...)):
    try:
        body = StockChange(quantity=quantity)
        stock_in(product_id, body.quantity)
    except ValidationError as e:
        return render_detail(request, product_id, error=validation_message(e), status_code=400)
    return RedirectResponse(f"/products/{product_id}?msg=stock_in", status_code=303)


@app.post("/products/{product_id}/stock-out")
def page_stock_out(request: Request, product_id: int, quantity: str = Form(...)):
    # TODO 8-7: 출고 처리 — page_stock_in과 거의 같지만 "재고 부족(400)"을 처리해야 합니다.
    #   ① try: body = StockChange(quantity=quantity) → stock_out(product_id, body.quantity)
    #   ② except ValidationError → 8-6의 ②와 동일
    #   ③ except HTTPException  → 8-6의 ③과 동일
    #   ④ 성공: RedirectResponse(f"/products/{product_id}?msg=stock_out", status_code=303)
    try:
        body = StockChange(quantity=quantity)
        stock_out(product_id, body.quantity)
    except ValidationError as e:
        return render_detail(request, product_id, error=validation_message(e), status_code=400)
    except HTTPException as e:
        if e.status_code == 404:
            raise
        return render_detail(request, product_id, error=e.detail, status_code=e.status_code)
    return RedirectResponse(f"/products/{product_id}?msg=stock_out", status_code=303)


@app.post("/products/{product_id}/delete")
def page_delete(request: Request, product_id: int):
    # TODO 8-8: 삭제 처리
    #   ① try: delete_product(product_id)
    #   ② except HTTPException → 8-6의 ③과 동일 (재고 남음 400)
    #   ③ 성공: RedirectResponse("/?msg=deleted", status_code=303)
    try:
        delete_product(product_id)
    except HTTPException as e:
        if e.status_code == 404:
            raise
        return render_detail(request, product_id, error=e.detail, status_code=e.status_code)
    return RedirectResponse("/?msg=deleted", status_code=303)
