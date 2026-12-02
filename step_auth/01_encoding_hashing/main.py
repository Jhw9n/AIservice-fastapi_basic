# =====================================================================
#  [인증 01] 인코딩 · 해시 · 비밀번호 저장  
# =====================================================================
#  🎯 꼭 구분할 3가지
#    1) 인코딩(Base64) : 누구나 되돌릴 수 있음 → 비밀이 아님!
#    2) 해시(SHA-256)  : 되돌릴 수 없음, 같은 입력 = 같은 출력
#    3) bcrypt         : 해시 + 랜덤 salt + 느리게 → 비밀번호 저장용
#
#  📚 TODO 1 → 6 순서로 작성
#  ▶ 실행 : python main.py
#  ✅ 채점 : pytest -v        (7개 모두 PASSED 가 목표)
# =====================================================================
import base64
import hashlib
import secrets

import bcrypt


def b64_encode(text: str) -> str:
    # TODO 1: 문자열 → bytes(.encode("utf-8")) → base64.b64encode → 다시 문자열(.decode("ascii"))
    pass


def b64_decode(data: str) -> str:
    # TODO 2: base64.b64decode(data) 결과(bytes)를 .decode("utf-8")
    pass


def basic_auth_header(username: str, password: str) -> str:
    # TODO 3: "Basic " + b64_encode("아이디:비밀번호")
    #   예) basic_auth_header("alice", "password") → "Basic YWxpY2U6cGFzc3dvcmQ="
    pass


def sha256_hex(text: str) -> str:
    # TODO 4: hashlib.sha256(bytes).hexdigest()  → 64자리 16진수 문자열
    pass


def hash_password(plain: str) -> str:
    # TODO 5-1: bcrypt.hashpw(bytes, bcrypt.gensalt()) → .decode("utf-8")
    pass


def verify_password(plain: str, hashed: str) -> bool:
    # TODO 5-2: bcrypt.checkpw(평문 bytes, 해시 bytes)
    pass


def safe_equals(a: str, b: str) -> bool:
    # TODO 6: secrets.compare_digest(a bytes, b bytes)
    #   == 대신 쓰는 이유: 앞 글자부터 비교하다 바로 멈추지 않아 응답 시간으로 추측할 수 없음
    pass


if __name__ == "__main__":
    header = basic_auth_header("alice", "password")
    print("Basic 헤더 :", header)
    if header:
        print("디코딩     :", b64_decode(header.split()[1]))
    print("sha256 두 번:", sha256_hex("password"), sha256_hex("password"))
    print("bcrypt 두 번:", hash_password("password"), hash_password("password"))

# ---------------------------------------------------------------------
# 🤔 생각해 보기
#   1) Basic 인증을 HTTPS 없이 쓰면 왜 위험할까?
#   2) 비밀번호를 SHA-256으로만 저장하면 무엇이 문제일까? (같은 입력 = 같은 출력)
#   3) bcrypt 해시는 매번 다른데, verify는 어떻게 맞다고 판단할까? (해시 문자열 안에 salt가 들어 있음)
# ---------------------------------------------------------------------
