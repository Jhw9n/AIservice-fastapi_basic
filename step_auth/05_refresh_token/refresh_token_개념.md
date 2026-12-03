# 07 Refresh Token — 개념과 실무

---

## 1. 왜 필요할까? — access token 하나로는 생기는 고민

04에서는 로그인하면 **access token 하나**를 받았습니다. 그런데 만료 시간을 정하기가 어렵습니다.

| 만료 시간       | 장점                     | 문제                                                                |
| --------------- | ------------------------ | ------------------------------------------------------------------- |
| **짧게** (15분) | 탈취돼도 15분 뒤면 못 씀 | 15분마다 **다시 로그인**해야 함 → 사용자 불편                       |
| **길게** (7일)  | 오래 로그인 유지         | 탈취되면 **7일 동안** 공격자가 마음대로 씀. 서버는 막을 방법이 없음 |

**해결:** 토큰을 **두 개**로 나눕니다.

|           | Access Token                      | Refresh Token                               |
| --------- | --------------------------------- | ------------------------------------------- |
| 용도      | **API 호출** (`/me`, `/memos` …)  | **새 access token 발급** (`/refresh`에서만) |
| 수명      | 짧게 (15분)                       | 길게 (7일)                                  |
| 보내는 곳 | 매 요청 `Authorization: Bearer …` | `/refresh`, `/logout`에만                   |
| 서버 저장 | ❌ 저장 안 함 (stateless)         | ✅ **저장** → 폐기 가능                     |
| 탈취되면  | 최대 15분 피해                    | 회전 + 재사용 감지로 탐지 · 차단            |

> 💡 **비유**: access token은 **1일 출입증**, refresh token은 출입증을 다시 받을 수 있는 **사원증**입니다. 출입증은 매일 문에서 보여 주고(자주 노출), 사원증은 출입증을 새로 받을 때만 꺼냅니다(덜 노출). 사원증 목록은 회사(서버)가 관리하므로 분실 신고하면 바로 정지할 수 있습니다.

---

## 2. 전체 흐름

```
① 로그인
   POST /token (alice / password)
   ← { access_token(15분), refresh_token(7일), token_type: "bearer", expires_in: 900 }

② API 사용 (15분 동안)
   GET /me   Authorization: Bearer <access>
   ← 200 {"username":"alice","role":"user"}

③ access 만료
   GET /me   ← 401 {"detail":"Token has expired"}

④ 재발급 (다시 로그인하지 않음)
   POST /refresh {"refresh_token": "<refresh>"}
   ← { 새 access, 새 refresh }        ← 회전: 쓴 refresh는 폐기

⑤ 다시 ②부터 …  (7일 동안 로그인 없이 계속 사용)

⑥ 로그아웃
   POST /logout {"refresh_token": "<refresh>"}   → 서버 저장소에서 폐기
```

---

## 3. 이 실습의 토큰 구조

```
access payload : {'sub': 'alice', 'role': 'user', 'type': 'access', 'exp': 1796270069}
refresh payload: {'sub': 'alice', 'type': 'refresh',
                  'jti': 'f1fc830e8c4a4ecab640d35b89871891',
                  'family': '0d4d75ea4e6a463caf63eda12f661b02', 'exp': 1796873969}
```

| 클레임   | 의미                             | 왜 필요?                                                            |
| -------- | -------------------------------- | ------------------------------------------------------------------- |
| `type`   | `"access"` / `"refresh"`         | refresh로 API를 호출하거나, access로 재발급받는 것을 **막기 위해**  |
| `jti`    | 토큰마다 고유 번호 (JWT ID)      | 서버 저장소에서 이 토큰을 찾고 **폐기 표시**하기 위해               |
| `family` | 같은 로그인에서 이어진 토큰 묶음 | 재사용이 감지되면 **그 로그인 전체**를 끊기 위해 (다른 기기는 유지) |
| `exp`    | 만료 시각                        | access 15분 · refresh 7일                                           |

**서버 저장소** (`REFRESH_STORE`, 실무에서는 DB 테이블이나 Redis)

```python
{
  "f1fc830e…": {"username": "alice", "family": "0d4d75ea…", "revoked": True,  "reason": "rotated"},
  "9a01b2c3…": {"username": "alice", "family": "0d4d75ea…", "revoked": False, "reason": None},
}
```

---

## 4. 실무 핵심 ① — 회전 (Rotation)

refresh token을 **한 번 쓰면 폐기**하고, 새 refresh token을 함께 줍니다.

```
R1 ──/refresh──▶ (R1 폐기: rotated) ──▶ 새 A2 + R2
R2 ──/refresh──▶ (R2 폐기: rotated) ──▶ 새 A3 + R3
```

**왜?** 같은 refresh token을 7일 내내 쓰면, 그 사이 한 번만 탈취돼도 공격자가 7일 동안 계속 재발급받을 수 있습니다. 회전하면 **토큰마다 한 번만 쓸 수 있어서** 탈취를 알아챌 수 있습니다.

## 5. 실무 핵심 ② — 재사용 감지 (Reuse Detection)

이미 쓴(rotated) refresh token이 **또 오면** 누군가 복사해 둔 것입니다. 탈취로 보고 **그 family 전체를 폐기**합니다.

```
정상 사용자: R1 ──/refresh──▶ R2 (R1 폐기)
공격자    : R1(복사본) ──/refresh──▶ ❌ "Refresh token reuse detected"
                                     → 같은 family(R2 포함) 모두 폐기
정상 사용자: R2 ──/refresh──▶ ❌ "Refresh token revoked"  → 다시 로그인
```

정상 사용자도 다시 로그인해야 하지만, **공격자는 완전히 차단**됩니다. 누가 진짜인지 서버는 알 수 없으므로, 안전한 쪽을 택하는 것입니다.

> 💡 다른 기기(다른 로그인 = 다른 family)는 영향을 받지 않습니다 (`test_other_login_not_affected`).

## 6. 실무 핵심 ③ — 로그아웃과 그 한계

```
POST /logout {"refresh_token": R3}  →  R3의 family 전체 폐기
POST /refresh R3                    →  401 "Refresh token revoked"
GET /me  (로그아웃 전에 받은 access) →  200 ← 아직 유효!
```

**access token은 서버에 저장하지 않으므로** 로그아웃해도 만료(15분)까지는 유효합니다. 이것이 access를 **짧게** 하는 이유입니다. 즉시 끊어야 하는 서비스(금융 등)는 access의 `jti`를 차단 목록(blacklist)에 넣는 방식을 추가로 씁니다.

---

## 7. 응답 정리

| 요청            | 상황                        | 상태 | 응답                                                                           |
| --------------- | --------------------------- | ---- | ------------------------------------------------------------------------------ |
| `POST /token`   | 정상 로그인                 | 200  | `{"access_token", "refresh_token", "token_type": "bearer", "expires_in": 900}` |
| `GET /me`       | access 사용                 | 200  | `{"username": "alice", "role": "user"}`                                        |
| `GET /me`       | **refresh로 호출**          | 401  | `Invalid token type`                                                           |
| `GET /me`       | access 만료                 | 401  | `Token has expired`                                                            |
| `POST /refresh` | 정상                        | 200  | 새 access + **새 refresh**                                                     |
| `POST /refresh` | **access를 넣음**           | 401  | `Invalid token type`                                                           |
| `POST /refresh` | **이미 쓴 refresh** 재사용  | 401  | `Refresh token reuse detected`                                                 |
| `POST /refresh` | 재사용 감지 후 최신 refresh | 401  | `Refresh token revoked`                                                        |
| `POST /refresh` | 로그아웃한 refresh          | 401  | `Refresh token revoked`                                                        |
| `POST /refresh` | refresh 만료                | 401  | `Refresh token has expired`                                                    |
| `POST /refresh` | 서버가 발급한 적 없는 jti   | 401  | `Invalid refresh token`                                                        |
| `POST /refresh` | 변조                        | 401  | `Invalid token`                                                                |
| `POST /logout`  | —                           | 200  | `{"message": "logged out"}`                                                    |

---

## 8. refresh token은 클라이언트 어디에 보관할까?

이 실습은 흐름을 눈으로 보기 위해 **JSON 응답 본문**으로 주고받습니다. 실무 웹 서비스에서는 **HttpOnly 쿠키**를 많이 씁니다.

|            | JSON 본문 (이 실습)                          | HttpOnly 쿠키                               |
| ---------- | -------------------------------------------- | ------------------------------------------- |
| 보관       | 앱 메모리 · 모바일 보안 저장소               | 브라우저 쿠키 (자바스크립트로 읽을 수 없음) |
| XSS 공격   | localStorage에 두면 **스크립트로 탈취 가능** | 스크립트로 읽을 수 없어 안전                |
| CSRF 공격  | 해당 없음                                    | 대비 필요 (`SameSite`, 경로 제한)           |
| 잘 맞는 곳 | 모바일 앱, Postman 학습                      | 브라우저 웹 서비스                          |

**쿠키 방식으로 바꾸면** (— 핵심 부분만)

```python
from fastapi import Response, Cookie

@app.post("/token")
def login(response: Response, form: OAuth2PasswordRequestForm = Depends()):
    ...
    tokens = issue_tokens(user)
    response.set_cookie("refresh_token", tokens.pop("refresh_token"),
                        httponly=True,             # 자바스크립트 접근 불가
                        secure=True,               # HTTPS에서만 전송 (로컬 개발은 False)
                        samesite="strict",
                        path="/refresh",           # /refresh 요청에만 쿠키가 붙음
                        max_age=7 * 24 * 3600)
    return tokens                                  # access_token만 본문으로

@app.post("/refresh")
def refresh(response: Response, refresh_token: str | None = Cookie(None)):
    ...  # 이 실습의 refresh 로직과 같음 — 새 refresh는 다시 set_cookie
```

> ⚠️ **access token은 localStorage에 두지 않는 것이 좋습니다.** 앱 메모리(변수)에 두고, 새로고침하면 `/refresh`로 다시 받는 방식이 일반적입니다.

---

## 9. 실무 체크리스트

- [ ] access는 짧게 (5~30분), refresh는 길게 (7~30일)
- [ ] 토큰에 `type` 클레임 → 서로 바꿔 쓰지 못하게
- [ ] refresh는 **서버에 저장** (`jti`) → 로그아웃 · 강제 만료 가능
- [ ] **회전**: 쓴 refresh는 폐기하고 새로 발급
- [ ] **재사용 감지**: 폐기된 refresh가 오면 family 전체 폐기
- [ ] 비밀번호 변경 · 계정 정지 시 그 사용자의 refresh 모두 폐기
- [ ] 웹이면 refresh는 HttpOnly + Secure + SameSite 쿠키
- [ ] 실무 저장소는 DB/Redis (이 실습의 dict는 서버를 재시작하면 사라짐)
- [ ] (선택) 원문 대신 refresh 토큰의 **해시**를 저장 → DB가 유출돼도 토큰을 쓸 수 없음

---

## 10. Postman으로 확인하기

```powershell
cd C:\workspaces\fastapi_basic\step_auth\07_refresh_token
uvicorn main:app --reload
```

### 준비 — 컬렉션 변수 자동 저장

컬렉션을 만들고 **Variables** 탭에 `access`, `refresh`, `old_refresh`를 추가합니다(값은 비워 둠).

### 요청 순서

**① 로그인** — `POST http://127.0.0.1:8000/token` → Body: **x-www-form-urlencoded** (`username`=alice, `password`=password)

Scripts → Post-response:

```javascript
const b = pm.response.json();
pm.collectionVariables.set("access", b.access_token);
pm.collectionVariables.set("refresh", b.refresh_token);
```

**② 내 정보** — `GET /me` → **Authorization** 탭: Bearer Token = `{{access}}` → 200

**③ refresh로 API 호출 (실패 확인)** — `GET /me`, Bearer Token = `{{refresh}}` → 401 `Invalid token type`

**④ 재발급** — `POST /refresh` → Body: **raw / JSON**

```json
{ "refresh_token": "{{refresh}}" }
```

Scripts → Post-response (회전된 새 토큰으로 갈아 끼우고, 옛 것은 보관):

```javascript
if (pm.response.code === 200) {
  const b = pm.response.json();
  pm.collectionVariables.set(
    "old_refresh",
    pm.collectionVariables.get("refresh"),
  );
  pm.collectionVariables.set("access", b.access_token);
  pm.collectionVariables.set("refresh", b.refresh_token);
}
```

→ 200, 새 토큰 쌍. Variables 탭에서 `refresh` 값이 **바뀐 것**을 확인합니다.

**⑤ 재사용 공격 흉내** — `POST /refresh` → Body `{"refresh_token": "{{old_refresh}}"}` → 401 `Refresh token reuse detected`

**⑥ 정상 사용자의 최신 토큰** — ④ 요청을 다시 Send → 401 `Refresh token revoked` (family 전체 폐기됨)

**⑦ 다시 로그인 후 로그아웃** — ① Send → `POST /logout`, Body `{"refresh_token": "{{refresh}}"}` → `{"message": "logged out"}`

**⑧ 로그아웃 후** — ④ Send → 401 `Refresh token revoked` / ② Send → **200** (access는 만료 전까지 유효 — 6장)

> 💡 **access 만료를 직접 보고 싶으면** `main.py`의 `ACCESS_TOKEN_EXPIRE = timedelta(seconds=20)`으로 바꾸고, 20초 뒤 ②를 보내세요 → `Token has expired` → ④ → ② 다시 200.
