# predict.py — 이미지 전처리 + 예측
import numpy as np
from PIL import Image
from tensorflow.keras.applications.mobilenet_v2 import decode_predictions

from model_loader import get_model


def preprocess(image: Image.Image) -> np.ndarray:
    """PIL 이미지 → 모델 입력 (1, 224, 224, 3), 값 범위 -1 ~ 1"""
    image = image.convert("RGB")                 # ★ 흑백(L)·팔레트(P)·RGBA 모두 3채널로 통일
    #   블로그: np.asarray(...)[..., :3] → 흑백 이미지는 (224, 224)라서 shape이 깨짐 (실측)
    image = image.resize((224, 224))             # MobileNetV2 입력 크기
    array = np.asarray(image, dtype=np.float32)  # (224, 224, 3), 0 ~ 255
    array = np.expand_dims(array, 0)             # (1, 224, 224, 3) — 배치 차원 추가
    return array / 127.5 - 1.0                   # -1 ~ 1 로 정규화 (= mobilenet_v2.preprocess_input)


def predict(image: Image.Image, top: int = 3) -> list[dict]:
    preds = get_model().predict(preprocess(image), verbose=0)   # (1, 1000) 확률
    results = decode_predictions(preds, top=top)[0]             # [(id, 이름, 확률), …]
    return [{"class": name, "confidence": f"{prob * 100:0.2f} %"} for _, name, prob in results]
