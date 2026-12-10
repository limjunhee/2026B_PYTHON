from fastapi import APIRouter
router = APIRouter() # 라우터 객체

from Service import ingest_doc, search_chunks, rag_agent

# 1) 사전 자료(sku_data.txt) 임베딩 저장
@router.post("/ingest")
async def ingest() :
    return ingest_doc()

# 2) 질문 -> 유사한 청크 조회
@router.post("/search")
async def search( body: dict ) :
    contents = body['contents']
    return { '질문' : contents , '결과' : search_chunks( contents ) }

# 3) 랭그래프 에이전트 ( 툴 2개 )
@router.post("/agent")
async def agent( body: dict ) :
    return rag_agent( body['contents'] )