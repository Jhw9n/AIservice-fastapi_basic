# =====================================================================
#  [Day3 실습 4] 이미지 분류 API — TensorFlow MobileNetV2 (블로그 코드 수정본)
# =====================================================================
#  파일 구조
#    main.py          ← API (지금 이 파일)
#    predict.py       ← 전처리 + 예측
#    model_loader.py  ← 모델 로드 (처음 한 번만)
#
#  ▶ 설치 : pip install -r requirements.txt     (tensorflow 약 375MB)
#  ▶ 실행 : uvicorn main:app                     (첫 실행 때 가중치 14MB 자동 다운로드)
#  ▶ /docs → POST /predict/image → Try it out → 이미지 파일 선택 → Execute
# =====================================================================
from io import BytesIO

from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from predict import predict

app = FastAPI(title="Day3 실습 4 - Image Classifier")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}


# ★ async def가 아니라 def:
#   model.predict()는 오래 걸리는 동기(CPU) 작업 → async def 안에서 돌리면 그동안 서버 전체가 멈춤
#   def로 만들면 FastAPI가 워커 쓰레드에서 실행 (쓰레드 수업 07 참고)
#   def에서는 await file.read() 대신 file.file.read() 사용
@app.post("/predict/image")
def predict_image(file: UploadFile = File(...)):
    extension = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:              # 블로그: 대문자 .JPG 거부, 200으로 문자열 응답
        raise HTTPException(status_code=400, detail="Image must be jpg, jpeg or png format!")
    try:
        image = Image.open(BytesIO(file.file.read()))
        image.load()                                     # 실제로 이미지인지 여기서 확인
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Invalid image file")
    return predict(image)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", reload=True)                 # 블로그: uvicorn.run(app, debug=True) → TypeError
