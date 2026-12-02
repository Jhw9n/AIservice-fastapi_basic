# config.py — 설정값 (다른 모듈을 import 하지 않음 → 순환 import 없음)
import os

# 운영에서는 반드시 환경변수로 설정 (기본값은 수업용)
#   키 만들기: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY = os.environ.get(
    "JWT_SECRET_KEY",
    "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",   # FastAPI 공식 문서 예시 키
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
