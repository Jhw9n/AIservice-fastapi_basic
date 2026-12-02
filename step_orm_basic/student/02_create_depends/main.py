# =====================================================================
#  [7.1 실습 02] 데이터 입력 — 첫 번째 방안: Depends + get_db  
# =====================================================================
#  🎯 목표
#    - Session 객체로 DB 작업을 한다.
#    - get_db 의존성 함수로 요청마다 세션을 열고(yield) 자동으로 닫는다.
#    - add → commit → refresh 흐름을 이해한다.
#
#  📚 작업 순서 : STEP 1 → 5
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ 테스트 (cmd / macOS·Linux 터미널. PowerShell은 curl.exe 또는 /docs)
#    curl -X POST "http://127.0.0.1:8000/users/" -H "Content-Type: application/json" -d "{\"username\":\"newuser\", \"email\":\"newuser@example.com\"}"
#    기대 결과 → {"id": 1, "username": "newuser", "email": "newuser@example.com"}
#  ▶ 확인 : SELECT * FROM users;
# =====================================================================

from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base

# ---------------------------------------------------------------------
# STEP 1. 실습 01의 DB 연결 / Base / User 모델을 그대로 가져오세요.
# ---------------------------------------------------------------------
# TODO 1-1
DATABASE_URL = "mysql+pymysql://root:mysql1234@localhost:3306/fastapi_db"

# TODO 1-2: engine, Base
engine = create_engine(DATABASE_URL)
Base = declarative_base()

# TODO 1-3: class User(Base) — users 테이블 (id, username, email)
class User(Base):
    __tablename__ = "users1"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(50), unique=True, index=True)

# ---------------------------------------------------------------------
# STEP 2. Pydantic 모델 (요청 바디 검증용)
# ---------------------------------------------------------------------
# TODO 2: class UserCreate(BaseModel): username: str / email: str
#   ※ User(SQLAlchemy, DB 테이블)와 UserCreate(Pydantic, 요청 데이터)는 다른 역할!
class UserCreate(BaseModel): 
    username: str 
    email: str

# ---------------------------------------------------------------------
# STEP 3. 의존성 함수 get_db
# ---------------------------------------------------------------------
# TODO 3:
#   def get_db():
#       ① db = Session(bind=engine)
#       ② try:     yield db        ← return이 아니라 yield! (요청 처리 동안 빌려줌)
#       ③ finally: db.close()      ← 에러가 나도 반드시 닫힘
def get_db():
      db = Session(bind=engine)
      try:     yield db         # ← return이 아니라 yield! (요청 처리 동안 빌려줌)
      finally: db.close() 

# TODO 4: 테이블 생성 — Base.metadata.create_all(bind=engine)
Base.metadata.create_all(bind=engine)
app = FastAPI()


# ---------------------------------------------------------------------
# STEP 5. 입력 API
# ---------------------------------------------------------------------
# TODO 5: POST /users/
#   매개변수 : user: UserCreate, db: Session = Depends(get_db)
#   ① new_user = User(username=user.username, email=user.email)   객체(행) 생성
#   ② db.add(new_user)                                            세션에 추가
#   ③ db.commit()                                                 DB에 확정 저장
#   ④ db.refresh(new_user)                                        DB가 만든 id 다시 읽기
#   ⑤ {"id": ..., "username": ..., "email": ...} 반환

@app.get("/")
def read_root():
     return {"message": "Hello~ user sign up service!!"}

@app.post("/users/")
def create_user(user: UserCreate, db : Session = Depends(get_db)):
     new_user = User(username=user.username, email=user.email)
     db.add(new_user)
     db.commit
     db.refresh(new_user)
     return {"id": new_user.id, "username": new_user.username,  "email": new_user.email}


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 같은 요청을 한 번 더 보내면? 응답 코드와 서버 터미널의 에러 메시지를 확인하세요.
#   2) ③ commit()을 지우고 요청하면 응답은 오는데 DB에는? (SELECT로 확인)
#   3) ④ refresh()를 지우면 응답의 id는?
# ---------------------------------------------------------------------
