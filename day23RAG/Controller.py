from fastapi import APIRouter
router = APIRouter() # 라우터 객체

# 서비스 메소드 가져옴
from Service import ingest_doc

# 1) 원문을 Postgre 벡터 임베딩
@router.post("/ingest")
async def ingest(body: dict):
    return ingest_doc( body['contents'] )