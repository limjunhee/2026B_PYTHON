# X-ray 분석 React 화면

이 폴더만 복사해 독립적으로 실행할 수 있습니다. Node.js와 npm이 필요합니다.

## 실행

```bash
npm install
npm run dev
```

터미널에 표시된 주소로 접속합니다. FastAPI도 별도로 실행해야 이미지 분석이 작동합니다. 기본 요청 주소는 `http://localhost:8000/predict`입니다. 다른 주소를 사용하려면 `.env.example`을 복사해 `.env`로 이름을 바꾼 뒤 값을 수정하고 Vite를 다시 시작하세요.

## FastAPI 연동 규격

- `POST /predict`, `multipart/form-data`
- 파일 필드명: `file` (`UploadFile = File(...)`)
- PNG, JPEG, WEBP를 전송합니다.
- React 주소(기본 `http://localhost:5173`)에 대한 FastAPI CORS 허용이 필요합니다. 실제 Vite 포트가 다르면 해당 주소도 허용하세요.
- `bbox`는 원본 이미지 기준 픽셀 좌표 `[x1, y1, x2, y2]`입니다.
- `confidence`는 0~1 또는 0~100입니다. `inference_time_ms`는 밀리초입니다.
- `status`는 `safe`/`normal`/`안전`/`정상` 또는 `danger`/`unsafe`/`위험`/`이상`을 인식합니다. 그 외나 누락 시 `확인 필요`로 표시합니다. 객체의 존재만으로 안전 여부를 결정하지 않습니다.

응답 예시:

```json
{
  "status": "danger",
  "inference_time_ms": 125.4,
  "detections": [
    { "id": 1, "label": "object", "confidence": 0.95, "bbox": [100, 120, 300, 350] }
  ]
}
```

탐지 결과가 없으면 `"detections": []`를 반환합니다. 응답이 다른 형식이면 `src/api/detectApi.js`의 `normalizeResult`에서 변환하세요. 합성 샘플 버튼은 실제 X-ray가 아닌 테스트 이미지를 서버에 전송합니다.
