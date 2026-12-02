# =====================================================================
#  [7.1 실습 01] 모델 정의 + create_all  
# =====================================================================
#  🎯 목표
#    - SQLAlchemy로 MySQL에 연결(create_engine)한다.
#    - 파이썬 클래스(모델)로 users 테이블을 정의한다.
#    - Base.metadata.create_all()로 테이블을 자동 생성한다.
#
#  ✅ 사전 준비
#    1) pip install -r ../../requirements.txt
#    2) MySQL 에서 :  CREATE DATABASE db_name;   (sql/setup.sql)
#
#  📚 작업 순서 : STEP 1 → 5 의 TODO를 차례대로 채우세요.
#
#  ▶ 실행 : (이 폴더에서) uvicorn main:app --reload
#  ▶ 확인 : 1) http://127.0.0.1:8000/  → {"message": "Hello, World!"}
#           2) MySQL : USE db_name; SHOW TABLES; SHOW CREATE TABLE users;
#              → id(INT, AUTO_INCREMENT, PK) / username(VARCHAR(50), UNIQUE) / email(VARCHAR(120))
# =====================================================================

from fastapi import FastAPI
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base

# ---------------------------------------------------------------------
# STEP 1. DB 연결
# ---------------------------------------------------------------------
# TODO 1-1: DATABASE_URL 작성
#   형식: "mysql+pymysql://계정:비밀번호@localhost:3306/db_name"
#          └DB종류┘└드라이버┘
DATABASE_URL = "mysql+pymysql://root:mysql1234@localhost:3306/fastapi_db"

# TODO 1-2: engine = create_engine(DATABASE_URL)
engine = create_engine(DATABASE_URL)

# ---------------------------------------------------------------------
# STEP 2. 모델의 부모 클래스
# ---------------------------------------------------------------------
# TODO 2: Base = declarative_base()
Base = declarative_base()

# ---------------------------------------------------------------------
# STEP 3. 모델(테이블) 정의
# ---------------------------------------------------------------------
# TODO 3: User 클래스를 Base를 상속해 만드세요.
#   __tablename__ = "users"                ← 빠뜨리면 InvalidRequestError
#   id       : Integer, 기본 키, 인덱스     Column(Integer, primary_key=True, index=True)
#   username : 문자열 50자, 고유, 인덱스    Column(String(50), unique=True, index=True)
#   email    : 문자열 120자                 ※ MySQL은 String에 길이 필수! String만 쓰면 CompileError

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(50), unique=True, index=True)

# ---------------------------------------------------------------------
# STEP 4. 테이블 생성
# ---------------------------------------------------------------------
# TODO 4: Base.metadata.create_all(bind=engine)
#   - 테이블이 없으면 생성, 있으면 아무것도 안 함
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------
# STEP 5. FastAPI 앱
# ---------------------------------------------------------------------
app = FastAPI()

# TODO 5: GET "/" → {"message": "Hello, World!"} 반환

@app.get("/")
def read_root():
    return {"message": "Hello, World!"}

# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 서버를 껐다 켜도 에러가 나지 않는 이유는?
#   2) User에 phone = Column(String(20))을 추가하고 재시작하면 users 테이블에 phone이 생길까?
# ---------------------------------------------------------------------
