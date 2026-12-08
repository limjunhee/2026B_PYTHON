from fastapi import APIRouter
router = APIRouter() # 라우터 객체

# 서비스 메소드 가져옴
from Service import ingest_doc, search_chunks, rag_gemini

# 3) 질문 -> 청크 유사도 -> LLM API REST
@router.post("/rag")
async def rag( body: dict):
    return rag_gemini( body['contents'])

# 1) 원문을 Postgre 벡터 임베딩
@router.post("/ingest")
async def ingest(body: dict):
    return ingest_doc( body['contents'] )

# 2) 질문 -> 청크 유사도 조회 REST
@router.post("/search")
async def search( body: dict ):
    contents = body["contents"]
    results = search_chunks(contents)
    return {'질문' : contents, "결과": results}

