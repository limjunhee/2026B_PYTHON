# 0) 공통 모델 
import onnxruntime as ort 
import numpy as np
session = ort.InferenceSession( "model.onnx")
from transformers import AutoTokenizer
from langchain_text_splitters import RecursiveCharacterTextSplitter
tokenizer =  AutoTokenizer.from_pretrained('jhgan/ko-sroberta-multitask') 
splitter = RecursiveCharacterTextSplitter(chunk_size=150 , chunk_overlap=25, separators=['\n\n','\n','.',' ',''])

# 0-1) 토큰나이즈/임베딩/평균풀링
def get_embedding( chunks ) :
    encoded = tokenizer( chunks , padding=True , truncation=True , max_length=128, return_tensors='np' )
    onnx_inputs = {   'input_ids' : encoded['input_ids'].astype( np.int64 ), 'attention_mask': encoded['attention_mask'].astype( np.int64 ) }
    embedding = session.run( None , onnx_inputs )[0]  
    mask_expanded = np.expand_dims( onnx_inputs['attention_mask'] , axis = -1 ).astype( np.float32 )
    sum_embeded = np.sum( embedding * mask_expanded,axis=1)
    sum_mask = np.clip( np.sum( mask_expanded, axis=1 )  , a_min=1e-9 , a_max=None )
    chunk_vectors = sum_embeded / sum_mask 
    return chunk_vectors # 벡터값 반환한다. 

# 0-2) 벡터 DB 연동 , pip install psycopg2-binary pgvector
import psycopg2
from pgvector.psycopg2 import register_vector
DB_CONFIG = { 'host':'127.0.0.1', 'port':5432, 'dbname':'mydb','user':'root','password':"1234" }

# 1) 원문 -> 벡터 저장 서비스 
def ingest_doc( content ) :
    chunks = splitter.split_text( content ) # 1. 청킹 
    vectors = get_embedding( chunks ) # 2. 토큰나이즈/임베딩/평균풀링
    # 3. 벡터 DB 연동
    conn = psycopg2.connect( **DB_CONFIG )  
    register_vector( conn )
    # 4. SQL 작성 
    # # DAO: 연결Conn -> 조작Prepared -> 결과ResultSet 
    # # py: 연결Conn -> 조작cursor
    with conn.cursor() as cur : 
        # cur.executemany( SQL , [ (값,값),(값,값)] ) # execute( SQL, ( 값 ) )
        cur.executemany( "insert into rag_chunks(chunk_no,content,embedding)values( %s, %s, %s )",
                        [ (i+1, chunks[i] , vectors[i]) for i in range( len(chunks ))] )
    conn.commit() # SQL 실행 완료 
    # 5. 벡터 DB 연결 종료 
    conn.close()
    return { "저장건수" : len(chunks) }