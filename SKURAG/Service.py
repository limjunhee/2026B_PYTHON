# 0) 공통 모델 ( day23RAG 와 동일 )
import onnxruntime as ort
import numpy as np
session = ort.InferenceSession( "model.onnx" ) # day23RAG 의 model.onnx , model.onnx.data 복사해서 사용
from transformers import AutoTokenizer
from langchain_text_splitters import RecursiveCharacterTextSplitter
tokenizer = AutoTokenizer.from_pretrained('jhgan/ko-sroberta-multitask')
splitter = RecursiveCharacterTextSplitter(chunk_size=150 , chunk_overlap=25, separators=['\n\n','\n','.',' ',''])

# 0-1) 토큰나이즈/임베딩/평균풀링
def get_embedding( chunks ) :
    encoded = tokenizer( chunks , padding=True , truncation=True , max_length=128, return_tensors='np' )
    onnx_inputs = { 'input_ids' : encoded['input_ids'].astype( np.int64 ), 'attention_mask': encoded['attention_mask'].astype( np.int64 ) }
    embedding = session.run( None , onnx_inputs )[0]
    mask_expanded = np.expand_dims( onnx_inputs['attention_mask'] , axis = -1 ).astype( np.float32 )
    sum_embeded = np.sum( embedding * mask_expanded , axis=1 )
    sum_mask = np.clip( np.sum( mask_expanded, axis=1 ) , a_min=1e-9 , a_max=None )
    return sum_embeded / sum_mask # 벡터값 반환

# 0-2) 벡터 DB 연동
import psycopg2
from pgvector.psycopg2 import register_vector
DB_CONFIG = { 'host':'127.0.0.1', 'port':5432, 'dbname':'mydb','user':'root','password':"1234" }

# 1) 성결대 자료(sku_data.txt) -> 벡터 저장
def ingest_doc() :
    # 1. 사전 자료 파일 읽기
    file = open( "sku_data.txt" , "r" , encoding="utf-8" )
    content = file.read()
    file.close()
    chunks = splitter.split_text( content ) # 2. 청킹
    vectors = get_embedding( chunks )       # 3. 임베딩
    # 4. 벡터 DB 저장
    conn = psycopg2.connect( **DB_CONFIG )
    register_vector( conn )
    with conn.cursor() as cur :
        cur.execute( "delete from sku_chunks" ) # 여러 번 실행해도 중복 저장 안 되게 기존 자료 삭제
        cur.executemany( "insert into sku_chunks(chunk_no,content,embedding)values( %s, %s, %s )",
                        [ (i+1, chunks[i] , vectors[i]) for i in range( len(chunks) ) ] )
    conn.commit()
    conn.close()
    return { "저장건수" : len(chunks) , "청크" : chunks }

# 2) 질문 -> 유사한 청크 조회
def search_chunks( contents ) :
    vector = get_embedding( [contents] )[0]
    conn = psycopg2.connect( **DB_CONFIG )
    register_vector( conn )
    with conn.cursor() as cur :
        cur.execute(
            """ select chunk_no, content, 1 - ( embedding <=> %s )
             from sku_chunks order by embedding <=> %s limit 3
            """, ( vector , vector ) )
        rows = cur.fetchall()
    conn.close()
    return [ { '청크번호':row[0], '원문':row[1], '유사도':row[2] } for row in rows ]

# 3) LLM 설정
from langchain_google_genai import ChatGoogleGenerativeAI
# Gemini ai 키 붙여넣기 ( 키 넣은 채로 git push 금지 )
GEMINI_API_KEY = "" 
LLM = ChatGoogleGenerativeAI(
    model = "gemini-3.5-flash-lite",
    google_api_key = GEMINI_API_KEY,
    temperature = 0.0
)

# 4) 랭그래프 도구(tool) 만들기 - 타입 꼭 명시
from langchain_core.tools import tool

# 4-1) 도구1 : 성결대 문서 검색
@tool
def search_sku( contents: str ) :
    """성결대학교의 학교 소개, 위치, 연락처, 교통, 수강신청, 성적 평가, 휴학/복학, 도서관 등 학교 정보를 검색할 때 사용합니다."""
    results = search_chunks( contents )
    content_text = ""
    for r in results :
        if r['유사도'] >= 0.35 : # 유사도 35% 이상만 사용
            content_text += f'-[청크 {r['청크번호']} 유사도:{r['유사도']:.2f} 원문:{r['원문']} ] \n'
    if content_text == "" :
        return "제공된 문서에서 관련 정보를 찾을 수 없습니다"
    return content_text

# 4-2) 도구2 : 평점으로 수강신청 가능 학점 계산
BASIC_LIMIT = 18 # 기본 최대 신청 학점
HONOR_LIMIT = 21 # 평점 4.0 이상 최대 학점
HONOR_GPA = 4.0  # 21학점 신청 가능한 평점 기준
@tool
def check_credit_limit( gpa: float , wanted_credits: int ) :
    """직전 학기 평점 평균(gpa)과 이번 학기에 듣고 싶은 학점(wanted_credits)을 받아 최대 신청 가능 학점과 신청 가능 여부를 계산할 때 사용합니다."""
    limit = HONOR_LIMIT if gpa >= HONOR_GPA else BASIC_LIMIT
    if wanted_credits <= limit :
        return f'평점 {gpa} 기준 최대 {limit}학점 신청 가능, {wanted_credits}학점 신청 가능'
    return f'평점 {gpa} 기준 최대 {limit}학점 신청 가능, {wanted_credits}학점은 {wanted_credits - limit}학점 초과로 신청 불가'

tools = [ search_sku , check_credit_limit ]
LLM_WITH_TOOLS = LLM.bind_tools( tools )

# 5) 랭그래프 구성
from langchain_core.messages import SystemMessage, HumanMessage
def agent_node( state ) :
    sys_msg = SystemMessage( content = """성결대학교 학생을 돕는 학사 안내 AI 에이전트입니다.
    학교 정보는 반드시 search_sku 도구로 찾아서 답변하고,
    평점과 학점으로 수강신청 가능 여부를 판단할 때는 직접 계산하지 말고 반드시 check_credit_limit 도구를 사용하세요.
    문서 검색 결과가 없으면 추측하지 말고 찾을 수 없다고 답변하세요.""")
    response = LLM_WITH_TOOLS.invoke( [sys_msg] + state['messages'] )
    return { "messages" : [response] }

from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode , tools_condition
workflow = StateGraph( MessagesState )
workflow.add_node( 'agent' , agent_node )
workflow.add_node( 'tools' , ToolNode( tools ) )
workflow.add_edge( START , 'agent' )
workflow.add_conditional_edges( 'agent' , tools_condition )
workflow.add_edge( 'tools' , 'agent' )
agent_graph = workflow.compile()

# 6) 랭그래프 서비스 실행
def rag_agent( contents ) :
    result = agent_graph.invoke(
        { "messages" : [ HumanMessage( content = contents ) ] },
        config = { "recursion_limit" : 10 } # 툴 2개 쓰면 5는 부족할 수 있어서 10
    )
    # 에이전트가 실행한 도구 이름만 모으기 ( type 이 'tool' 인 메시지 )
    used_tools = [ m.name for m in result['messages'] if m.type == 'tool' ]
    answer = result['messages'][-1].content[0]['text']
    return { '질문' : contents , '답변' : answer , '사용도구' : used_tools }