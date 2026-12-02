# 실습 4 자동 검증 — pytest -v
#  인터넷 없이도 돌 수 있도록, 학습되지 않은 같은 구조의 모델(weights=None)과
#  가짜 클래스 이름으로 바꿔서 "파이프라인"을 검증합니다. (실제 정확도 검증 아님)
from io import BytesIO

import numpy as np
import pytest
import tensorflow as tf
from fastapi.testclient import TestClient
from PIL import Image

import model_loader
import predict as predict_module
from main import app


@pytest.fixture(autouse=True)
def offline_model(monkeypatch):
    model = tf.keras.applications.MobileNetV2(weights=None)          # 같은 구조, 다운로드 없음
    monkeypatch.setattr(predict_module, "get_model", lambda: model)

    def fake_decode(preds, top=3):
        idx = np.argsort(preds[0])[::-1][:top]
        return [[(f"n{i:08d}", f"class_{i}", float(preds[0][i])) for i in idx]]
    monkeypatch.setattr(predict_module, "decode_predictions", fake_decode)


client = TestClient(app)


def image_bytes(mode="RGB", size=(640, 480), fmt="PNG") -> bytes:
    color = 128 if mode in ("L", "P") else (200, 100, 50, 255)[: len(mode)]
    buf = BytesIO()
    Image.new(mode, size, color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.mark.parametrize("mode", ["RGB", "RGBA", "L", "P"])
def test_preprocess_shape_and_range(mode):
    x = predict_module.preprocess(Image.new(mode, (640, 480)))
    assert x.shape == (1, 224, 224, 3)
    assert x.min() >= -1.0 and x.max() <= 1.0


def test_predict_returns_top3():
    result = predict_module.predict(Image.new("RGB", (300, 300), (10, 200, 30)))
    assert len(result) == 3
    assert set(result[0]) == {"class", "confidence"}
    assert result[0]["confidence"].endswith(" %")


@pytest.mark.parametrize("name, fmt", [("cat.jpg", "JPEG"), ("cat.JPG", "JPEG"), ("cat.png", "PNG"), ("gray.png", "PNG")])
def test_upload_ok(name, fmt):
    data = image_bytes("L" if name.startswith("gray") else "RGB", fmt=fmt)
    r = client.post("/predict/image", files={"file": (name, data, "image/*")})
    assert r.status_code == 200
    assert len(r.json()) == 3


@pytest.mark.parametrize("name", ["cat.gif", "notes.txt", "noext"])
def test_upload_bad_extension(name):
    r = client.post("/predict/image", files={"file": (name, b"abc", "application/octet-stream")})
    assert r.status_code == 400
    assert "jpg" in r.json()["detail"]


def test_upload_not_an_image():
    r = client.post("/predict/image", files={"file": ("fake.jpg", b"this is not an image", "image/jpeg")})
    assert r.status_code == 400
    assert r.json() == {"detail": "Invalid image file"}
