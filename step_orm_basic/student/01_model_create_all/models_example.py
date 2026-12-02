# =====================================================================
#  [7.1 실습 01-2] 다양한 Column 옵션 모델  
# =====================================================================
#  🎯 목표 : Column 옵션(nullable, default, autoincrement, ForeignKey, comment)을
#            모두 사용한 모델을 만들고, 기본값이 자동으로 들어가는지 확인한다.
#
#  ▶ 실행 : (이 폴더에서) python models_example.py      ← uvicorn 아님!
#  ▶ 확인 : SHOW CREATE TABLE members;  /  SELECT * FROM members;
# =====================================================================
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base

DATABASE_URL = "mysql+pymysql://root:mysql1234@localhost:3306/fastapi_db"          # TODO 0: main.py와 같은 URL
engine = create_engine(DATABASE_URL) if DATABASE_URL else None
Base = declarative_base()


class Parent(Base):
    __tablename__ = "parents"
    # TODO 1: id(Integer, 기본 키, 자동 증가) / name(String(50), NULL 불가)
    #   ※ Member의 ForeignKey("parents.id")가 이 테이블을 참조합니다.
    #     이 클래스가 없으면 create_all 시 NoReferencedTableError
    id = Column(Integer, primary_key=True , autoincrement=True)   # ← 옵션을 완성하세요
    name = Column(String(50), nullable=False)


class Member(Base):
    __tablename__ = "members"
    # TODO 2: 아래 컬럼을 완성하세요. (모든 컬럼에 comment="..." 추가)
    #   id         Integer      기본 키, autoincrement=True           comment="기본 키"
    #   username   String(50)   unique, nullable=False, index          comment="사용자 이름"
    #   email      String(120)  unique, nullable=False                 comment="이메일 주소"
    #   is_active  Boolean      default=True                           comment="활성 상태"
    #   created_at DateTime     default=datetime.now                   comment="생성 타임스탬프"
    #                           ※ datetime.now() (X) → 서버 시작 시각으로 고정됨
    #                             datetime.now   (O) → INSERT할 때마다 실행됨
    #   grade      Float                                               comment="사용자 등급"
    #   parent_id  Integer      ForeignKey("parents.id")               comment="상위 ID"
    id = Column(Integer, primary_key=True,autoincrement=True,comment="기본 키") 
    username = Column(String(50),unique=True,nullable=False, index=True, comment="사용자 이름")
    email = Column(String(120),unique=True,nullable=False, index=True, comment="이메일 주소")
    is_active = Column(Boolean, default=True, comment="활성 상태")
    created_at = Column(DateTime ,default=datetime.now , comment="생성 시간")
    grade = Column(Float, comment="사용자 등급")
    parent_id = Column(Integer, ForeignKey("parents.id"), comment="부모의 ID 참조")


if __name__ == "__main__":
    # TODO 3: 테이블 생성 — Base.metadata.create_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # TODO 4: 기본값 확인
    #   with Session(engine) as db:
    #       ① parent = Parent(name="개발팀") → add → commit
    #       ② member = Member(username="kim", email="kim@example.com", parent_id=parent.id)
    #          → add → commit → refresh
    #       ③ print로 member.is_active / created_at / grade / parent_id 출력
    #          → is_active=True, created_at=현재 시각이 자동으로 들어갔나요?
    #   ※ 두 번 실행하면 username 중복 에러 → username을 바꿔서 실행
    with Session(engine) as db:
        parent = Parent(name = "개발팀")
        db.add(parent)
        db.commit()

        username = f"seoyumi_{datetime.now():%H%M%S}"
        member = Member(username = username, email = f"{username}@ex.com",parent_id = parent.id)
        db.add(member)
        db.commit()
        db.refresh(member)

        print("저장된 회원:", member.id, member.username)
        print("- is_active (기본값) :", member.is_active)
        print("외래키 :", member.parent_id)
