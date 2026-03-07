"""
최소한의 작동하는 서버 - 배포 테스트용
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.get("/")
async def root():
    return HTMLResponse("""
    <html>
        <head><title>Simple Server</title></head>
        <body>
            <h1>Server is running!</h1>
            <p>This is a simple test server.</p>
        </body>
    </html>
    """)

@app.get("/api/test")
async def test():
    return {"status": "ok", "message": "API is working"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
