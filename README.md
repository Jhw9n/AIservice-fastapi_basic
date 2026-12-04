# FastAPI 수업 정리

HYUNDAI AI Insight Campus 수업에서 실습한 FastAPI 코드 모음입니다.

| 폴더 | 내용 |
|---|---|
| `step_start` | FastAPI 첫걸음. 앱 만들기, HTML 템플릿(`/`)과 JSON(`/about`) 응답 |
| `step_routing` | 라우팅. 경로 매개변수(`/items/{id}`), 쿼리 매개변수(`skip`, `limit`) |
| `step_pydantic` | Pydantic 모델로 요청 데이터 검증 (`POST /items/`) + 실무 과제 |
| `step_thread` | 파이썬 스레드. Thread, Lock, GIL, ThreadPoolExecutor, Queue, FastAPI 스레드풀 |
| `step_orm_basic` | SQLAlchemy ORM 기초. 모델 생성/`create_all` → `get_db` Depends → sessionmaker → 조회 → 상품 실습 |
| `step_user_mysql` | MySQL 회원관리 (가입/조회/수정/탈퇴). v1은 PyMySQL로 SQL 직접 작성, v2는 구조 분리. Postman 컬렉션 포함 |
| `step_auth` | 인증과 세션 (아래 참고) |
| `product_v1` | 재고관리 실습 프로젝트 (강사용/학생용 + 테스트) |

## step_auth 세부

| 폴더 | 내용 |
|---|---|
| `01_encoding_hashing` | 인코딩과 해싱 (비밀번호 저장) |
| `02_basic_auth` | HTTP Basic 인증 |
| `03_jwt_basics` | JWT 발급/검증 기초 (위조·만료 테스트용 `postman_server.py` 포함) |
| `04_jwt_api` | JWT로 로그인하고 보호된 API 호출 (Bearer) |
| `05_refresh_token` | Access/Refresh 토큰, 토큰 회전(rotation), 재사용 탐지 |
| `06_session` | 세션 방식 인증 |
| `07_practice_memo` | 인증을 적용한 메모 실습 |
| `auth_수업교안` | 수업 교안 HTML |

## 실행 방법

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd step_start            # 원하는 폴더로 이동
python -m uvicorn main:app --reload
```

- 폴더마다 `main.py`가 있고, 일부는 `test_main.py`가 있어 `pytest -v`로 확인합니다.
- MySQL 실습(`step_orm_basic`, `step_user_mysql`)은 DB `fastapi_db`가 필요합니다.
