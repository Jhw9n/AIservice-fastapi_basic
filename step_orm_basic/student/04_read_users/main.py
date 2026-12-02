# =====================================================================
#  [7.1 실습 04] 입력 + 조회 — 실무 표준 형태  
# =====================================================================
#  🎯 목표
#    - sessionmaker(공장) + get_db(Depends) 를 함께 사용한다. (실무 표준)
#    - 중복 입력 시 IntegrityError를 잡아 rollback 후 409로 응답한다.
#    - query / filter / offset / limit / first / all 로 데이터를 조회한다.
#    - response_model + from_attributes 로 ORM 객체를 그대로 반환한다.
#
#  📚 작업 순서 : STEP 1 → 6
#
#  ▶ 실행 : uvicorn main:app --reload
#  ▶ 만들 API
#    POST /users/                   입력 (201, 중복이면 409)
#    GET  /users/?skip=0&limit=10   목록
#    GET  /users/{user_id}          1명 (없으면 404)
#    GET  /users/search?username=   username으로 검색 (없으면 404)
#  ▶ 테스트 : http://127.0.0.1:8000/docs  또는 Postman
# =====================================================================

from typing import List

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# ---------------------------------------------------------------------
# STEP 1. DB 연결 + 세션 공장 + Base
# ---------------------------------------------------------------------
DATABASE_URL = ""    # TODO 1-1
# TODO 1-2: engine
# TODO 1-3: SessionLocal = sessionmaker(autoflush=False, bind=engine)
# TODO 1-4: Base
DATABASE_URL = "mysql+pymysql://root:mysql1234@localhost:3306/fastapi_db"
# TODO 1-2: engine, Base
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autoflush=False, bind=engine)
Base = declarative_base()

# ---------------------------------------------------------------------
# STEP 2. SQLAlchemy 모델 — users2 (실습 01과 동일)
# ---------------------------------------------------------------------
# TODO 2
class User(Base):
    __tablename__ = "users2"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(50), unique=True, index=True)


# ---------------------------------------------------------------------
# STEP 3. Pydantic 모델
# ---------------------------------------------------------------------
# TODO 3-1: UserCreate — username: str, email: str
class UserCreate(BaseModel): 
    username: str 
    email: str

# TODO 3-2: UserOut    — id: int, username: str, email: str
#   + model_config = ConfigDict(from_attributes=True)
#     → ORM 객체(user.id, user.username ...)를 읽어 응답을 만들 수 있게 함
#       (없으면 ORM 객체를 return 할 때 검증 에러 500)
class UserOut(BaseModel):
    model_config = {"from_attributes": True}
    id: int
    username: str
    email: str

# ---------------------------------------------------------------------
# STEP 4. 의존성 get_db — 실습 02와 같되 Session(bind=engine) 대신 SessionLocal()
# ---------------------------------------------------------------------
# TODO 4
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# TODO: Base.metadata.create_all(bind=engine)
Base.metadata.create_all(bind=engine)
app = FastAPI(title="실습 04 - 입력 + 조회")


# ---------------------------------------------------------------------
# STEP 5. 입력 — @app.post("/users/", response_model=UserOut, status_code=201)
# ---------------------------------------------------------------------
# TODO 5:
#   ① new_user = User(...) → db.add(new_user)
#   ② try:    db.commit()
#      except IntegrityError:          (from sqlalchemy.exc)
#          db.rollback()               ← 실패한 트랜잭션 취소
#          raise HTTPException(409, "이미 존재하는 username입니다.")
#   ③ db.refresh(new_user)
#   ④ return new_user                  ← dict로 만들지 않고 객체 그대로!
@app.post("/users/", response_model=UserOut, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    new_user = User(username=user.username, email = user.email)
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="이미 존재하는 사용자 입니다.")
    db.refresh(new_user)
    return new_user



# ---------------------------------------------------------------------
# STEP 6. 조회(read)
#   ⚠️ 선언 순서: /users/ → /users/search → /users/{user_id}
#      search를 {user_id} 아래에 두면 "search"를 user_id(int)로 해석해서 422
# ---------------------------------------------------------------------
# TODO 6-1: GET /users/   response_model=List[UserOut]
#   매개변수 skip: int = 0, limit: int = 10
#   return db.query(User).order_by(User.id).offset(skip).limit(limit).all()
@app.get("/users/", response_model=List[UserOut])
def read_users(skip: int = 0, limit:int=10, db:Session = Depends(get_db)):
    return db.query(User).order_by(User.id).offset(skip).limit(limit).all()



# TODO 6-2: GET /users/search   response_model=UserOut
#   매개변수 username: str   (쿼리 매개변수)
#   user = db.query(User).filter_by(username=username).first()
#   None이면 404 "User not found"
@app.get("/users/search", response_model=UserOut)
def search_user(username: str, db: Session = Depends(get_db)):
    # SELECT * FROM users WHERE username = :username LIMIT 1
    user = db.query(User).filter_by(username=username).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# TODO 6-3: GET /users/{user_id}   response_model=UserOut
#   user = db.query(User).filter(User.id == user_id).first()     (또는 db.get(User, user_id))
#   None이면 404 "User not found"


@app.get("/users/{user_id}", response_model=UserOut)
def read_user(user_id: int, db: Session = Depends(get_db)):
    # SELECT * FROM users WHERE id = :user_id LIMIT 1
    user = db.query(User).filter(User.id == user_id).first()
    # 같은 결과: user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# ---------------------------------------------------------------------
# ✅ 테스트 체크리스트
#   [ ] 같은 username 두 번 → 두 번째 409
#   [ ] 중복 후 다른 username 입력 → id가 하나 건너뛰는 이유는? (AUTO_INCREMENT)
#   [ ] /users/?skip=1&limit=1 → 두 번째 회원 1명만
#   [ ] /users/99 → 404
#   [ ] /users/search?username=newuser → 1명
# ---------------------------------------------------------------------
