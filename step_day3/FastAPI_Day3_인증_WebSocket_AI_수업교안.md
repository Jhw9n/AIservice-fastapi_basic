# FastAPI Day3 — OAuth2 인증 · JWT · WebSocket 채팅 · AI 이미지 분류

> **참고**: [velog — [Fast API] 3일차. FastAPI Auth](https://velog.io/@mingming_eee/Fast-API-Day3) (FastAPI 공식 문서 Security 튜토리얼 기반)
> **검증 환경**: Python 3.10 · FastAPI 0.162.5 · PyJWT 2.15.1 · passlib 1.7.4 + bcrypt 4.0.1 · websockets 16.1 · TensorFlow 2.22.0
> 블로그 코드를 **먼저 그대로 실행**해 문제를 확인한 뒤 수정본을 만들었습니다. 수정본은 실습 4개 모두 자동 테스트 **34개를 통과**했고, 실습 3은 실제 서버(uvicorn)와 WebSocket 클라이언트로도 확인했습니다.
> 실행 코드: `step_day3/part1 ~ part4` (각 폴더에 `test_main.py` 포함)

---

## 학습 목표

- OAuth2 Password 흐름(`/token` 로그인 → Bearer 토큰 → 보호된 API)을 설명하고 구현할 수 있다.
- 비밀번호를 bcrypt로 해시하고, JWT로 토큰을 발급·검증할 수 있다.
- 기능별로 파일을 나누고 **순환 import 없이** 구조를 잡을 수 있다.
- WebSocket으로 실시간 채팅 서버를 만들 수 있다.
- 업로드한 이미지를 TensorFlow 모델로 분류하는 API를 만들 수 있다.

---

## 0. 블로그 코드 검증 결과 — 무엇을 고쳤나 (꼭 확인!)

| 실습 | 블로그 코드 | 실제 실행 결과 | 수정 |
|---|---|---|---|
| 1 | `/users/me`에 `response_model` 없음 | 응답에 **`hashed_password`가 그대로 노출** | `response_model=User` |
| 1 | 설명에는 `token.py`, 코드는 `auth_token.py` | `token.py`로 만들면 **FastAPI를 import하는 순간 ImportError** (파이썬 표준 모듈 `token`을 가림) | `auth_token.py` 유지 + 경고 |
| 2 | `from jose import …` | `python-jose` 미설치 → `ModuleNotFoundError` | **PyJWT**로 교체 (FastAPI 공식 문서 현재 방식) |
| 2 | `Annotated`, `Depends` import 누락 | `NameError` | import 추가 |
| 2 | `from fastapi import OAuth2PasswordRequestForm` | `ImportError` | `from fastapi.security import …` |
| 2 | `main.py` ↔ `crud.py` 서로 import | 순환 import | `config → security → db → dependencies → routers → main` 한 방향 |
| 2 | `/users/me`가 `Depends(oauth2_scheme)` 사용 | 사용자가 아니라 **토큰 문자열**이 들어옴 | `Depends(get_current_active_user)` |
| 3 | `main.py`는 `sockets`를 import, 파일은 `websockets.py` | `ModuleNotFoundError: No module named 'sockets'` | 파일 이름 `sockets.py` |
| 3 | 파일 이름 `websockets.py` | **uvicorn이 시작되지 않음** (`websockets` 라이브러리를 가림) | `sockets.py` |
| 3 | `message.json()` | Pydantic v2 사용 중단 경고 | `model_dump_json()` |
| 3 | 퇴장 알림을 평문으로 전송 | 화면의 `JSON.parse`에서 에러 | 모든 메시지를 JSON으로 |
| 3 | 잘못된 토큰에 `HTTPException` | 실제 서버는 **HTTP 403으로 거절**, 브라우저는 이유를 모름 | accept 후 **1008 + 이유**로 close |
| 4 | `np.asarray(...)[..., :3]` | **흑백·팔레트 이미지에서 shape이 `(1, 224, 3)`으로 깨짐** | `image.convert("RGB")` |
| 4 | `uvicorn.run(app, debug=True)` | `debug` 매개변수가 없어 TypeError | `uvicorn.run("main:app", reload=True)` |
| 4 | 확장자 검사가 대소문자 구분 | `photo.JPG` 거부 | `.lower()`, 실패 시 400 |
| 4 | `async def` + 무거운 `model.predict` | 예측하는 동안 서버 전체가 멈춤 | `def` + `file.file.read()` |

---

## 1. 준비

```bash
pip install -r requirements.txt                          # 실습 1~3 (.venv에 없는 것은 pyjwt뿐)
pip install -r part4_image_classifier/requirements.txt   # 실습 4 (tensorflow 약 375MB)
```

> 💡 수업용 `.venv`에는 passlib, bcrypt 4.0.1, websockets, python-multipart가 이미 있습니다. 실습 4의 tensorflow, pillow, numpy는 없습니다. 모두 Python 3.11 Windows용 설치 파일이 있는 것을 확인했습니다.

각 실습은 폴더 안에서 실행합니다.

```bash
cd part2_oauth2_jwt
uvicorn main:app --reload
pytest -v                      # 자동 검증
```

---

## 2. 실습 1 — Simple OAuth2 (Password + Bearer)

### 2-1. 흐름

```
① POST /token  (form: username, password)
        └→ 비밀번호 확인 → {"access_token": "johndoe", "token_type": "bearer"}
② GET /users/me   헤더 Authorization: Bearer johndoe
        └→ oauth2_scheme: 헤더에서 토큰 꺼냄 (없으면 401)
        └→ get_current_user: 토큰 → 사용자 (없으면 401)
        └→ get_current_active_user: disabled면 400
        └→ 응답 (response_model=User → 해시 제외)
```

> ⚠️ 실습 1의 토큰은 **username 그 자체**이고, 해시는 `"fakehashed" + 비밀번호`입니다. 흐름을 익히기 위한 가짜이며, 실습 2에서 진짜(JWT, bcrypt)로 바꿉니다.

### 2-2. 파일 구조

| 파일 | 역할 |
|---|---|
| `main.py` | 앱 생성 + 라우터 등록 |
| `schemas.py` | `User`(응답용) / `UserInDB`(해시 포함, DB용) |
| `auth.py` | 가짜 DB · `get_user` · `fake_hash_password` |
| `auth_token.py` | 토큰 → 사용자 의존성 (**`token.py` 금지**) |
| `routers.py` | `/token`, `/users/me` |

### 2-3. 코드

```python
# schemas.py
from pydantic import BaseModel

class User(BaseModel):
    """사용자에게 보여 줘도 되는 정보 (응답용)"""
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    """DB에 저장되는 정보 — 비밀번호 해시 포함 (응답에 절대 노출 금지)"""
    hashed_password: str
```

```python
# auth.py
from schemas import UserInDB

fake_users_db = {
    "johndoe": {"username": "johndoe", "full_name": "John Doe", "email": "johndoe@example.com",
                "hashed_password": "fakehashedsecret", "disabled": False},        # 비밀번호: secret
    "alice":   {"username": "alice", "full_name": "Alice Wonderson", "email": "alice@example.com",
                "hashed_password": "fakehashedsecret2", "disabled": True},        # 비밀번호: secret2
}

def get_user(db: dict, username: str) -> UserInDB | None:
    if username in db:
        return UserInDB(**db[username])
    return None

def fake_hash_password(password: str) -> str:
    return "fakehashed" + password
```

```python
# auth_token.py   ← token.py로 이름 짓지 말 것!
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from auth import fake_users_db, get_user
from schemas import User, UserInDB

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")   # Authorization: Bearer <토큰> 꺼내기

def fake_decode_token(token: str) -> UserInDB | None:
    return get_user(fake_users_db, token)                 # 실습 1: 토큰 = username

async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid authentication credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
```

```python
# routers.py
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from auth import fake_hash_password, fake_users_db
from auth_token import get_current_active_user
from schemas import User, UserInDB

router = APIRouter()

@router.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    if fake_hash_password(form_data.password) != user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    return {"access_token": user.username, "token_type": "bearer"}

@router.get("/users/me", response_model=User)          # ★ 해시 노출 방지
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user
```

```python
# main.py
from fastapi import FastAPI
from routers import router

app = FastAPI()
app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", port=5005)
```

### 2-4. 테스트 (실측)

**Swagger**: http://127.0.0.1:8000/docs → **[Authorize]** → `johndoe` / `secret` → `GET /users/me` → Try it out

| 요청 | 결과 |
|---|---|
| `POST /token` johndoe / secret | 200 `{"access_token": "johndoe", "token_type": "bearer"}` |
| `POST /token` johndoe / wrong | 400 `Incorrect username or password` |
| `GET /users/me` + `Bearer johndoe` | 200 `{"username": "johndoe", "email": …, "full_name": "John Doe", "disabled": false}` |
| `GET /users/me` + `Bearer alice` (비활성) | **400** `Inactive user` (로그인 자체는 성공) |
| 토큰 없음 | 401 `Not authenticated` |

> 🔍 **실험**: `response_model=User`를 지우고 다시 호출해 보세요. 응답에 `"hashed_password": "fakehashedsecret"`이 나옵니다(블로그 원본 실측). `get_current_user`가 `UserInDB`를 돌려주기 때문입니다.

---

## 3. 실습 2 — OAuth2 + JWT (파일 분리)

### 3-1. 라이브러리

| 역할 | 블로그 | 이 교안 | 이유 |
|---|---|---|---|
| JWT | `python-jose` | **PyJWT** | FastAPI 공식 문서가 PyJWT로 바뀜. 7.2 교안·step_auth와 동일 |
| 비밀번호 | `passlib[bcrypt]` | `passlib[bcrypt]` | 수업용 `.venv`에 1.7.4가 있고, bcrypt 4.0.1과 조합해 동작 확인 |

| | python-jose | PyJWT |
|---|---|---|
| import | `from jose import jwt, JWTError` | `import jwt` / `from jwt import InvalidTokenError` |
| encode / decode | `jwt.encode(...)` / `jwt.decode(..., algorithms=[...])` | 같음 |
| 검증 실패 예외 | `JWTError` | `InvalidTokenError` (만료 `ExpiredSignatureError` 포함) |

> ⚠️ passlib 1.7.4는 bcrypt **4.1 이상**과 함께 쓰면 경고가 납니다. 그래서 bcrypt를 4.0.1로 고정합니다(루트 requirements와 동일).

### 3-2. 파일 구조와 import 방향

```
main ─▶ routers ─▶ dependencies ─▶ db ─▶ security ─▶ config
                         └──────▶ models
```

블로그는 `main.py`가 `crud.py`를 쓰고, `crud.py`도 `main.py`에서 `app`을 가져와 **서로 import**했습니다. 이 교안은 **한 방향으로만** import하도록 나눴습니다.

| 파일 | 역할 |
|---|---|
| `config.py` | SECRET_KEY, ALGORITHM, 만료 시간 (아무것도 import 하지 않음) |
| `models.py` | Token, TokenData, User, UserInDB |
| `security.py` | 비밀번호 해시·검증, JWT 생성 (FastAPI와 무관한 순수 함수) |
| `db.py` | 가짜 사용자 DB (bcrypt 해시) |
| `dependencies.py` | `oauth2_scheme`, `authenticate_user`, `get_current_user`, `get_current_active_user` |
| `routers.py` | `/token`, `/users/me/`, `/users/me/items/` |
| `main.py` | 앱 + 라우터 등록 |

### 3-3. 코드

```python
# config.py
import os

SECRET_KEY = os.environ.get(
    "JWT_SECRET_KEY",
    "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",   # FastAPI 공식 문서 예시 키
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
```

```python
# models.py
from pydantic import BaseModel

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str
```

```python
# security.py
from datetime import datetime, timedelta, timezone
import jwt                                    # PyJWT
from passlib.context import CryptContext
from config import ALGORITHM, SECRET_KEY

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
```

```python
# db.py
from security import get_password_hash

fake_users_db = {
    "johndoe": {
        "username": "johndoe", "full_name": "John Doe", "email": "johndoe@example.com",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "secret"
        "disabled": False,
    },
    "alice": {
        "username": "alice", "full_name": "Alice Wonderson", "email": "alice@example.com",
        "hashed_password": get_password_hash("secret2"),
        "disabled": True,
    },
}
```

```python
# dependencies.py
from typing import Annotated
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from config import ALGORITHM, SECRET_KEY
from db import fake_users_db
from models import TokenData, User, UserInDB
from security import verify_password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_user(db: dict, username: str) -> UserInDB | None:
    if username in db:
        return UserInDB(**db[username])
    return None

def authenticate_user(db: dict, username: str, password: str) -> UserInDB | None:
    user = get_user(db, username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> UserInDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = get_user(fake_users_db, username=token_data.username)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
```

```python
# routers.py
from datetime import timedelta
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm      # fastapi가 아니라 fastapi.security
from config import ACCESS_TOKEN_EXPIRE_MINUTES
from db import fake_users_db
from dependencies import authenticate_user, get_current_active_user
from models import Token, User
from security import create_access_token

router = APIRouter()

@router.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    access_token = create_access_token(data={"sub": user.username},
                                       expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return Token(access_token=access_token, token_type="bearer")

@router.get("/users/me/", response_model=User)
async def read_users_me(current_user: Annotated[User, Depends(get_current_active_user)]):
    return current_user

@router.get("/users/me/items/")
async def read_own_items(current_user: Annotated[User, Depends(get_current_active_user)]):
    return [{"item_id": "Foo", "owner": current_user.username}]
```

```python
# main.py
from fastapi import FastAPI
from routers import router

app = FastAPI()
app.include_router(router)
```

> 💡 **`Annotated[str, Depends(...)]`**와 **`str = Depends(...)`**는 같은 뜻입니다. `Annotated`는 "타입은 str, 값은 Depends로 채움"을 타입 힌트 안에 함께 적는 방식으로, 현재 FastAPI 공식 문서가 권장합니다.

> 💡 **`-> Token` 반환 타입**: `response_model=Token`과 같은 효과입니다. 반환값이 Token 형식인지 검증하고 문서에도 표시됩니다.

### 3-4. 테스트 (실측, 자동 테스트 9개 통과)

| 요청 | 결과 |
|---|---|
| `POST /token` johndoe / secret | 200 + JWT (payload: `{"sub": "johndoe", "exp": …}`) |
| 비밀번호 틀림 | 401 + `www-authenticate: Bearer` |
| `GET /users/me/` + Bearer 토큰 | 200 사용자 정보 (해시 없음) |
| `GET /users/me/items/` | `[{"item_id": "Foo", "owner": "johndoe"}]` |
| alice 토큰 (비활성) | 400 `Inactive user` |
| 만료 · 변조 · sub 없는 토큰 | 401 `Could not validate credentials` |

---

## 4. 실습 3 — WebSocket 채팅

### 4-1. HTTP와 WebSocket

| | HTTP | WebSocket |
|---|---|---|
| 연결 | 요청 1번 → 응답 1번 → 끝 | 한 번 연결하면 계속 유지 |
| 방향 | 클라이언트가 요청해야 서버가 응답 | **서버도 먼저 보낼 수 있음** (양방향) |
| 용도 | 일반 API | 채팅, 알림, 실시간 시세, 게임 |
| 주소 | `http://` | `ws://` (HTTPS면 `wss://`) |

```
브라우저 ──(HTTP 요청: Upgrade: websocket)──▶ 서버
         ◀──────(101 Switching Protocols)────   ← accept()
         ◀═══════ 양방향 메시지 주고받기 ═══════▶
```

### 4-2. 파일 구조

| 파일 | 역할 |
|---|---|
| `main.py` | 앱 + `/`에서 `index.html` 제공 |
| `sockets.py` | `/ws/{token}` WebSocket 엔드포인트 (**`websockets.py` 금지**) |
| `connection.py` | 접속 목록 관리, 전체 전송(broadcast) |
| `models.py` | Message (type: chat / system) |
| `dependencies.py` | 토큰(= 사용자 id) → 이메일 |
| `index.html` | 채팅 화면 |

> 🚨 **`websockets.py`로 이름 지으면 서버가 켜지지 않습니다.** uvicorn이 WebSocket 처리에 쓰는 `websockets` 라이브러리를 가리기 때문입니다. 실측 에러: `ImportError: cannot import name '__version__' from 'websockets'`. 실습 1의 `token.py`와 같은 함정입니다. **표준 모듈이나 설치한 라이브러리와 같은 이름의 파일을 만들지 마세요.**

### 4-3. 코드

```python
# models.py
from typing import Literal
from pydantic import BaseModel

class Message(BaseModel):
    type: Literal["chat", "system"] = "chat"   # 채팅 / 입장·퇴장 알림 구분
    username: str
    text: str
```

```python
# dependencies.py
users = {
    1: {"email": "user1@example.com"},
    2: {"email": "user2@example.com"},
    3: {"email": "user3@example.com"},
}

class InvalidToken(Exception):
    """토큰이 잘못되었을 때 — 메시지가 WebSocket close의 reason이 됨"""

def get_current_username(token: str) -> str:
    try:
        user_id = int(token)
    except ValueError:
        raise InvalidToken("Invalid token format")
    user = users.get(user_id)
    if user is None:
        raise InvalidToken("User not found")
    return user["email"]
```

```python
# connection.py
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str) -> None:
        for connection in list(self.active_connections):     # 복사본으로 순회
            try:
                await connection.send_text(message)
            except Exception:
                self.disconnect(connection)                  # 끊긴 연결 정리

manager = ConnectionManager()
```

```python
# sockets.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from connection import manager
from dependencies import InvalidToken, get_current_username
from models import Message

router = APIRouter()

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    try:
        username = get_current_username(token)
    except InvalidToken as e:
        await websocket.accept()
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason=str(e))
        return

    await manager.connect(websocket)
    await manager.broadcast(Message(type="system", username=username, text="joined the chat").model_dump_json())
    try:
        while True:
            data = await websocket.receive_text()        # 메시지가 올 때까지 대기
            await manager.broadcast(Message(username=username, text=data).model_dump_json())
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(Message(type="system", username=username, text="left the chat").model_dump_json())
```

```python
# main.py
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from sockets import router as socket_router

app = FastAPI()
app.include_router(socket_router)

INDEX_HTML = Path(__file__).parent / "index.html"

@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML.read_text(encoding="utf-8")
```

> 💡 블로그의 `Path('index.html').read_text()`는 두 가지 문제가 있습니다. **다른 폴더에서 실행하면 파일을 못 찾고**, **Windows에서는 기본 인코딩(cp949) 때문에 한글 HTML이 깨질 수 있습니다.** 이 파일 기준 경로를 쓰고 `encoding="utf-8"`을 지정하세요.

`index.html`(채팅 화면)은 `part3_websocket_chat/index.html`에 있습니다. 블로그와 다른 점은 다음과 같습니다.

- 접속 주소: `ws://127.0.0.1:8000` 고정 대신 `ws://${location.host}` 사용
- 받은 메시지: HTML 이스케이프 후 표시 (`<script>` 같은 메시지가 실행되는 XSS 방지)
- 연결 종료: `onclose`에서 종료 코드와 이유 표시
- 입력: Enter 키로 전송

### 4-4. 테스트

1. `uvicorn main:app --reload`
2. **브라우저 창 2개**로 http://127.0.0.1:8000 접속
3. 한쪽 창에서 토큰 `1`, 다른 창에서 토큰 `2`를 입력하고 Connect → 메시지 주고받기
4. 한쪽 창을 닫으면 다른 창에 퇴장 알림이 표시됨
5. 토큰 `99`로 Connect → `연결 종료 (code 1008 - User not found)` 표시

**실측** (실제 uvicorn + Python WebSocket 클라이언트)

```
A: {"type":"system","username":"user1@example.com","text":"joined the chat"}
A: {"type":"system","username":"user2@example.com","text":"joined the chat"}
B: {"type":"system","username":"user2@example.com","text":"joined the chat"}
A: {"type":"chat","username":"user2@example.com","text":"안녕하세요"}
B: {"type":"chat","username":"user2@example.com","text":"안녕하세요"}
A(B 퇴장): {"type":"system","username":"user2@example.com","text":"left the chat"}
token=99:  close code=1008 reason='User not found'
token=abc: close code=1008 reason='Invalid token format'
```

> 🔍 **왜 accept 후에 close할까?** accept 전에 예외를 내면 uvicorn은 연결을 **HTTP 403으로 거절**합니다. 브라우저는 code 1006(비정상 종료)만 보고 이유를 알 수 없습니다(실측). 일단 accept한 뒤 1008(정책 위반) + reason으로 닫아야 브라우저의 `onclose`에서 이유를 볼 수 있습니다.

> ⚠️ **테스트 도구와 실제 서버의 차이**: FastAPI의 TestClient에서는 accept 전 예외도 1008로 보였지만, 실제 uvicorn에서는 403이었습니다. **중요한 동작은 실제 서버로도 확인하세요.**

---

## 5. 실습 4 — AI 이미지 분류 (TensorFlow MobileNetV2)

### 5-1. 흐름

```
이미지 업로드 (UploadFile)
  └→ PIL로 열기 → RGB 변환 → 224×224 → 배열 (1, 224, 224, 3) → -1~1 정규화
       └→ MobileNetV2 (ImageNet 1000개 클래스) → 확률 (1, 1000)
            └→ decode_predictions → 상위 3개 [{"class": "Egyptian_cat", "confidence": "…%"}, …]
```

| 개념 | 설명 |
|---|---|
| MobileNetV2 | 모바일용 가벼운 이미지 분류 모델. ImageNet으로 **미리 학습된** 가중치 사용 |
| 사전 학습 가중치 | 처음 실행할 때 약 14MB를 자동으로 내려받아 `사용자폴더/.keras/models/`에 저장 |
| 정규화 | 0~255 → -1~1 (`x / 127.5 - 1`). `mobilenet_v2.preprocess_input`과 같음(실측) |
| decode_predictions | 1000개 확률을 "클래스 이름 + 확률" 상위 N개로 변환 |

### 5-2. 코드

```python
# model_loader.py
from functools import lru_cache
import tensorflow as tf

@lru_cache(maxsize=1)                     # 처음 한 번만 로드, 이후에는 재사용
def get_model():
    model = tf.keras.applications.MobileNetV2(weights="imagenet")
    print("Model Load Successfully")
    return model
```

```python
# predict.py
import numpy as np
from PIL import Image
from tensorflow.keras.applications.mobilenet_v2 import decode_predictions
from model_loader import get_model

def preprocess(image: Image.Image) -> np.ndarray:
    image = image.convert("RGB")                 # ★ 흑백·팔레트·RGBA 모두 3채널로
    image = image.resize((224, 224))
    array = np.asarray(image, dtype=np.float32)  # (224, 224, 3)
    array = np.expand_dims(array, 0)             # (1, 224, 224, 3)
    return array / 127.5 - 1.0                   # -1 ~ 1

def predict(image: Image.Image, top: int = 3) -> list[dict]:
    preds = get_model().predict(preprocess(image), verbose=0)
    results = decode_predictions(preds, top=top)[0]
    return [{"class": name, "confidence": f"{prob * 100:0.2f} %"} for _, name, prob in results]
```

```python
# main.py
from io import BytesIO
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from predict import predict

app = FastAPI()
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

@app.post("/predict/image")
def predict_image(file: UploadFile = File(...)):          # ★ def (async def 아님)
    extension = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Image must be jpg, jpeg or png format!")
    try:
        image = Image.open(BytesIO(file.file.read()))      # def에서는 file.file.read()
        image.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Invalid image file")
    return predict(image)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", reload=True)
```

### 5-3. 블로그에서 고친 점 — 실측 근거

**① 흑백 이미지 버그**

| 이미지 모드 | 블로그 전처리 결과 shape | 수정본 |
|---|---|---|
| RGB | (1, 224, 224, 3) ✅ | (1, 224, 224, 3) |
| RGBA (PNG 투명) | (1, 224, 224, 3) ✅ | (1, 224, 224, 3) |
| **L (흑백)** | **(1, 224, 3)** ❌ → 모델 에러 | (1, 224, 224, 3) |
| **P (팔레트 PNG)** | **(1, 224, 3)** ❌ | (1, 224, 224, 3) |

흑백 이미지는 채널 축이 없는 `(224, 224)` 배열이라 `[..., :3]`이 엉뚱한 축을 자릅니다. `convert("RGB")`로 해결합니다.

**② async def vs def** — 블로그 작성자는 `TypeError: a bytes-like object is required, not 'coroutine'` 때문에 `async def` + `await file.read()`로 바꿨습니다. 그런데 `model.predict()`는 오래 걸리는 CPU 작업이라, `async def` 안에서 돌리면 **예측하는 동안 다른 모든 요청이 멈춥니다**(쓰레드 수업 07의 `/async-block`과 같은 현상). `def`로 만들면 FastAPI가 워커 쓰레드에서 실행합니다. 이때는 `await file.read()` 대신 `file.file.read()`를 씁니다.

**③ 그 외**: `uvicorn.run(app, debug=True)`는 `debug` 매개변수가 없어 에러가 납니다. `photo.JPG`(대문자)는 거부되고, 형식이 틀리면 **200**으로 문자열이 응답됩니다. 각각 `.lower()`와 **400** 에러로 바꿨습니다.

### 5-4. 테스트

1. `uvicorn main:app` → 첫 요청 때 "Model Load Successfully" (가중치 다운로드에 몇 초 걸림)
2. http://127.0.0.1:8000/docs → `POST /predict/image` → Try it out → 고양이·강아지 사진 선택 → Execute

```json
[{"class": "Egyptian_cat", "confidence": "…%"}, {"class": "tabby", "confidence": "…%"}, {"class": "tiger_cat", "confidence": "…%"}]
```

| 테스트 | 결과 (자동 테스트 13개 통과) |
|---|---|
| jpg · JPG · png · 흑백 png | 200 + 상위 3개 |
| gif · txt · 확장자 없음 | 400 `Image must be jpg, jpeg or png format!` |
| 확장자는 jpg인데 내용이 이미지가 아님 | 400 `Invalid image file` |

> ⚠️ **검증 범위**: 검증 환경에서는 Google 서버(가중치·클래스 목록) 접속이 막혀 있었습니다. 그래서 **같은 구조의 학습되지 않은 모델**로 업로드 → 전처리 → 예측 → 응답 전 과정을 검증했습니다. **실제 분류 정확도(예: 고양이 사진 → Egyptian_cat)는 수업 PC에서 첫 실행으로 확인**하세요. 인터넷이 막힌 교실이라면 가중치 파일(`mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224.h5`)과 `imagenet_class_index.json`을 미리 `사용자폴더\.keras\models\`에 넣어 두면 됩니다.

---

## 6. 자주 나는 에러

| 에러 | 원인 | 해결 |
|---|---|---|
| `ImportError … partially initialized module 'token'` | 파일 이름 `token.py` | `auth_token.py` 등으로 변경 |
| `ImportError: cannot import name '__version__' from 'websockets'` | 파일 이름 `websockets.py` | `sockets.py`로 변경 |
| `ModuleNotFoundError: No module named 'jose'` | python-jose 미설치 | PyJWT 사용 (`pip install pyjwt`) |
| `ImportError: cannot import name 'OAuth2PasswordRequestForm' from 'fastapi'` | import 위치 | `from fastapi.security import …` |
| `NameError: name 'Annotated' is not defined` | import 누락 | `from typing import Annotated` |
| `ImportError … (most likely due to a circular import)` | 파일끼리 서로 import | 한 방향 import 구조로 |
| `Form data requires "python-multipart"` | 패키지 없음 | `pip install python-multipart` |
| 응답에 `hashed_password` 노출 | response_model 없음 | `response_model=User` |
| WebSocket `JSON.parse` 에러 | 서버가 JSON이 아닌 문자열 전송 | 모든 메시지를 JSON으로 |
| `TypeError: … bytes-like object …, not 'coroutine'` | `def` 함수에서 `file.read()` 사용 | `def`면 `file.file.read()`, `async def`면 `await file.read()` |
| `TypeError: run() got an unexpected keyword argument 'debug'` | uvicorn에 debug 없음 | `reload=True` |
| 이미지 예측 중 서버가 멈춤 | `async def` 안에서 `model.predict` | `def`로 선언 |

---

## 7. 정리

| 실습 | 핵심 |
|---|---|
| 1 Simple OAuth2 | `OAuth2PasswordBearer`(토큰 꺼내기) + `OAuth2PasswordRequestForm`(로그인 폼) + 의존성 체인(`get_current_user` → `get_current_active_user`) |
| 2 OAuth2 + JWT | bcrypt 해시 + JWT(sub, exp), 한 방향 import 구조, `Annotated` |
| 3 WebSocket | `accept` → `receive_text` 반복 → `broadcast`, 끊김은 `WebSocketDisconnect`, 거절은 1008 close |
| 4 AI | UploadFile → PIL → 전처리 → 모델 → decode, 무거운 작업은 `def` |

**공통 교훈**
- 표준 모듈·라이브러리와 **같은 파일 이름 금지** (`token.py`, `websockets.py`)
- DB용 모델(`UserInDB`)과 응답용 모델(`User`)을 분리하고 `response_model`로 지키기
- 오래 걸리는 동기 작업(DB, 모델 예측)은 `def`
- 테스트 도구만 믿지 말고 **실제 서버로 확인**

---

## 8. 실습 과제

1. **실습 1 → 2 비교**: 같은 `/users/me` 요청에서 실습 1의 토큰(`johndoe`)과 실습 2의 토큰(JWT)을 각각 jwt.io에 붙여 보고 차이를 설명하세요. 실습 1의 토큰은 왜 위조가 쉬울까요?
2. **실습 2 확장**: `role` 필드를 추가하고, `admin`만 접근할 수 있는 `/admin`을 만드세요(일반 사용자 403).
3. **실습 3 + 2 결합**: WebSocket 토큰을 사용자 id 대신 **실습 2의 JWT**로 바꾸세요. `ws://…/ws/{JWT}`로 접속하고, 이메일 대신 username을 표시합니다. 만료된 토큰은 1008로 닫아야 합니다.
4. **실습 3 확장**: 접속자 목록 `GET /users/online`을 만들고, 1:1 귓속말(`/w 상대 메시지`)을 구현해 보세요.
5. **실습 4 확장**: 업로드 크기를 5MB로 제한하고(초과 시 413), `top` 쿼리 매개변수로 결과 개수(1~10)를 받으세요.
