# =====================================================================
#  [인증 02] HTTP Basic 인증  
# =====================================================================
#  📚 TODO 1 → 3 순서로 작성
#  ▶ 실행 : uvicorn main:app --reload
#    curl.exe http://127.0.0.1:8000/users/me -u alice:password
#    브라우저 http://127.0.0.1:8000/users/me  → 로그인 창
#  ✅ 채점 : pytest -v        (7개 모두 PASSED)
# =====================================================================
import secrets

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI(title="인증 02 - Basic")
security = HTTPBasic()          # Authorization 헤더에서 아이디·비밀번호를 꺼내 줌

USERS = {"alice": "password", "bob": "1234"}


def get_current_username(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    # TODO 1:
    #   ① saved = USERS.get(credentials.username)
    saved = USERS.get(credentials.username)
    #   ② ok = secrets.compare_digest(credentials.password.encode("utf-8"),
    #                                 (saved or "x" * 16).encode("utf-8"))
    #      ※ 없는 아이디여도 비교를 한 번 해서, 응답 시간으로 아이디 존재 여부가 드러나지 않게
    ok = secrets.compare_digest(credentials.password.encode("utf-8"),
                                  (saved or "x" * 16).encode("utf-8"))
    #   ③ saved가 None이거나 ok가 False면
    #      raise HTTPException(status_code=401, detail="Unauthorized",
    #                          headers={"WWW-Authenticate": "Basic"})
    if saved is None or not ok:
        raise HTTPException(status_code=401, detail="Unauthorized",
                            headers={"WWW-Authenticate": "Basic"})
    #   ④ credentials.username 반환
    return credentials.username


# TODO 2: GET /public → {"message": "누구나 볼 수 있음"}  (인증 없음)
@app.get("/public")
def public():
    return {"message": "누구나 볼 수 있음"}

# TODO 3: GET /users/me → {"username": username}
#   매개변수: username: str = Depends(get_current_username)
#   → 이 함수가 실행되기 "전에" 인증 검사가 먼저 실행됨
@app.get("/users/me")
def read_current_user(username: str = Depends(get_current_username)):
    return {"username": username}


# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) 인증 정보 없이 요청했을 때와 비밀번호가 틀렸을 때, 401 응답의 detail이 다른 이유는?
#   인증 정보를 아예 안 보내면 HTTPBasic이 의존성 단계에서 직접 401을 돌려주는데, 이때 detail은 "Not authenticated"입니다.
#   정보는 왔는데 틀린 경우는 내가 쓴 raise HTTPException(...)이 응답해서 "Unauthorized"가 나옵니다. 401을 만드는 주체가 다르기 때문
#   2) headers={"WWW-Authenticate": "Basic"}를 빼면 브라우저에서 어떤 차이가 생길까?
#   라우저가 "로그인이 필요하다"는 신호를 못 받아서 아이디/비밀번호 입력 창이 뜨지 않고, 그냥 401 JSON만 보입니다.
#   (API 호출 자체는 똑같이 401이지만, 브라우저 로그인 창이 사라집니다.)
#   3) Basic 인증은 매 요청마다 비밀번호를 보낸다. 어떤 문제가 있을까? → 04 JWT로
#   청할 때마다 비밀번호가 네트워크를 오가니 노출 위험이 커집니다. HTTPS가 아니면 Base64만 풀면 바로 보이고,
#   서버도 매번 비밀번호를 검증해야 해서 부담이 큽니다. 로그아웃도 불가능합니다.
#   그래서 로그인 한 번으로 토큰을 받아 쓰는 JWT(다음 단계 04)로 넘어갑니다.
# ---------------------------------------------------------------------
