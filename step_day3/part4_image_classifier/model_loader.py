# model_loader.py — TensorFlow 모델 로드 (처음 한 번만)
from functools import lru_cache

import tensorflow as tf


@lru_cache(maxsize=1)                     # 두 번째 호출부터는 이미 로드한 모델을 그대로 반환
def get_model():
    """
    ImageNet(1000개 클래스)으로 사전 학습된 MobileNetV2를 불러옵니다.
    ⚠️ 처음 실행할 때 가중치 파일(약 14MB)을 인터넷에서 내려받아
       사용자 폴더의 .keras/models/ 에 저장합니다. (이후에는 저장된 파일 사용)
    """
    model = tf.keras.applications.MobileNetV2(weights="imagenet")
    print("Model Load Successfully")
    return model
