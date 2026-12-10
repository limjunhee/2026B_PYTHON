import uvicorn
from fastapi import FastAPI
from Controller import router

# 0) 컨트롤러 라우터 연결
app = FastAPI()
app.include_router( router )

# 1) 메인 화면(index.html) 반환 - 같은 서버(8080)에서 열어야 fetch 요청이 막히지 않음
from fastapi.responses import FileResponse
@app.get("/")
async def index() :
    return FileResponse( "index.html" )

# 2) fast api 실행
if __name__ == "__main__" :
    uvicorn.run( "AppStart:app", host="127.0.0.1", port=8080, reload=True )