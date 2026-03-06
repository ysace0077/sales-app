"""
최소한의 작동하는 서버 - 배포 테스트용
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import os

app = FastAPI(title="Sales App - Minimal")

@app.get("/")
async def root():
    return {"status": "ok", "message": "Server is running", "python_version": os.sys.version}

@app.get("/health")
async def health():
    return {"status": "healthy"}

# 기본 API 엔드포인트들
@app.get("/api/ACE/list")
async def ace_list():
    return {"data": [], "message": "Minimal server - no database"}

@app.get("/api/ACE/sellers-list")
async def sellers():
    return {"sellers": ["전광훈", "이호만", "이창훈"]}

@app.get("/api/ACE/years")
async def years():
    return {"years": [2024, 2025, 2026]}

@app.get("/api/ACE/purposes")
async def purposes():
    return {"purposes": []}

@app.get("/api/ACE/customer-filters")
async def customer_filters():
    return {"customers": []}

@app.get("/api/ACE/calendar")
async def calendar(year: int, month: int, seller: str = ""):
    return {"data": []}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
