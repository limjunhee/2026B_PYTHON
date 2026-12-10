-- Active: 1796357272930@@127.0.0.1@5432@mydb


-- [1] 포스트그레에서 pg 벡터를 활성화함
CREATE EXTENSION if not EXISTS vector;

-- [2] 벡터 저장할 테이블 생성
create table if not exists rag_chunks(
    id SERIAL PRIMARY KEY,      -- SERIAL <--> Auto_Increment
    chunk_no int,               -- 청크번호
    content text,               -- 원문
    embedding vector(768)       -- vector(차원) = 임베딩 모델의 출력 차원 수
);

-- 3) 테이블 조회
select * FROM rag_chunks;