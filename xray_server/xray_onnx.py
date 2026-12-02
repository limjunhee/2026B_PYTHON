# 코랩에서 학습한 ONNX 파일 추론하는 FASTAPI 서버 ( X-ray 금지 품목 분류 )
# 1) 첨부파일 의존성 설치 : pip install python-multipart
# 2) 현재 파이썬 버전 확인: py -0
# 3) 오닉스 호환용 py3.12 설치 : winget install "Python 3.12"
# 4) ctrl+shift+p에서 '> Python:select interpreter' -> 3.12 선택
# 5) ONNX 런타임 의존성 설치: pip install onnxruntime
# 6) 이 파일과 같은 폴더에 코랩에서 받은 convnext_xray.onnx , convnext_xray.onnx.data , labels 폴더 두기
import onnxruntime as ort

import uvicorn
from fastapi import FastAPI, UploadFile
from fastapi.middleware.cors import CORSMiddleware # [추가] React 연결 허용
from PIL import Image
import io
import numpy as np
import glob, time # [추가] 라벨 파일 찾기 , 추론 시간 측정
# 1) 서버 실행
app = FastAPI()
# [추가] CORS : React( localhost:5173 ) 에서 오는 요청 허용
app.add_middleware( CORSMiddleware, allow_origins=[ "http://localhost:5173" ], allow_methods=[ "*" ], allow_headers=[ "*" ] )
if __name__ == "__main__":
    uvicorn.run( 'xray_onnx:app',host="127.0.0.1",port=8000,reload=True ) # '파일명:app'

# 3) (서버 실행시 1번) ONNX 파일 가져오기 .
session = ort.InferenceSession("convnext_xray.onnx")
model_name = session.get_inputs()[0].name # ONNX 런타임 입력 텐서 이름 추출한다.
# [추가] 품목 번호 -> 이름 ( 코랩 셀 1 에서 출력한 data.yaml 의 names 순서 )
names = [ 'Baton', 'Pliers', 'Hammer', 'Powerbank', 'Scissors', 'Wrench',
          'Gun', 'Bullet', 'Sprayer', 'HandCuffs', 'Knife', 'Lighter' ]

# 2) 업로드 파일 REST
@app.post("/predict") # [변경] React 연동 규격 주소
async def predict( file: UploadFile ) : # UploadFile 타입의 객체로 비동기
    # 1) 업로드된 이미지 바이트로 가져오기
    image_bytes = await file.read()
    # 2) RGB 변환 ( [변경] 리사이징은 물건별로 잘라낸 뒤에 )
    full_img = Image.open( io.BytesIO( image_bytes) ).convert('RGB')
    W, H = full_img.size # 원본 가로, 세로 픽셀

    # [추가] 업로드 파일 이름으로 라벨 파일 찾기 ( 'SIX_P02226.jpg' -> labels/test/SIX_P02226.txt )
    name = file.filename.rsplit( '.', 1 )[0]
    label_list = glob.glob( f'labels/**/{name}.txt', recursive=True )
    if not label_list : # 데이터셋에 없는 사진 -> 물건 위치를 알 수 없음 ( 화면에 '확인 필요' )
        return { 'status' : 'unknown', 'inference_time_ms' : 0, 'detections' : [] }

    detections = []
    start = time.time()
    # [추가] 라벨 파일 한 줄 = 물건 하나 : 박스 부분만 잘라서 하나씩 추론 ( 코랩 셀 2 와 같은 방식 )
    for line in open( label_list[0] ) :
        if line.strip() == '' :
            continue
        gt, xc, yc, w, h = map( float, line.split()[:5] )
        # 0~1 비율 -> 원본 픽셀 좌표 ( 왼쪽, 위, 오른쪽, 아래 ) = React 의 bbox [ x1, y1, x2, y2 ]
        box = ( max( 0, int( (xc - w/2) * W ) ), max( 0, int( (yc - h/2) * H ) ),
                min( W, int( (xc + w/2) * W ) ), min( H, int( (yc + h/2) * H ) ) )
        img = full_img.crop( box ).resize( (128,128) ) # [변경] 학습 사진 크기 32 -> 128

        # 3) 텐서 타입과 동일한 차원으로 정규화 = ( 1,3,128,128 ) # import numpy as np
        # 코랩에서 TF.to_tensor 대신에 넘파이 이용하여 정규화 # 운영서버에 파이토치 설치 제약
        img = np.array( img, dtype=np.float32 ) / 255.0  # 이미지 ( H, W, C ) #  0 ~ 255 -> 0 ~ 1
        img = np.transpose( img , ( 2, 0, 1 ) ) # 이미지 ( C, H, W )    # 텐서 형식으로 변경
        tensor = np.expand_dims( img , axis=0 ) # 이미지 ( N, C, H, W ) # (배치,채널,높이,가로)
        # 4) ONNX추론모드 , 파이토치 대신에 onnx 런타임 사용한다.
        pred = session.run( None, { model_name:tensor} )[0]
        prob = np.exp( pred[0] ) / np.exp( pred[0] ).sum() # [추가] 소프트맥스 : 점수 -> 확률
        pred_class = int( np.argmax( prob ) ) # 가장 큰 확률 가진 인덱스 반환

        detections.append( { 'id' : len( detections ) + 1, 'label' : names[ pred_class ],
                             'confidence' : float( prob[ pred_class ] ), 'bbox' : list( box ) } )

    # 5) 반환 [변경] React 연동 규격 형식 : 12종 모두 금지 품목 -> 1개라도 있으면 위험
    return { 'status' : 'danger' if detections else 'safe',
             'inference_time_ms' : ( time.time() - start ) * 1000,
             'detections' : detections }
