"""
OpenCollab-Insight Backend API
基于 FastAPI 构建的开源协作网络分析服务
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from api.routes import router
import os

app = FastAPI(
    title="OpenCollab-Insight API",
    description="开源协作网络分析与智能洞察服务",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 路由
app.include_router(router, prefix="/api/v1")

# 获取前端文件路径 (backend 的上级目录，即项目根目录)
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
INDEX_HTML_PATH = os.path.join(PROJECT_ROOT, "index.html")

@app.get("/")
async def serve_frontend():
    """提供前端首页"""
    print(f"[DEBUG] Looking for index.html at: {INDEX_HTML_PATH}")
    print(f"[DEBUG] File exists: {os.path.exists(INDEX_HTML_PATH)}")
    if os.path.exists(INDEX_HTML_PATH):
        return FileResponse(INDEX_HTML_PATH, media_type="text/html")
    return {"message": "Welcome to OpenCollab-Insight API", "docs": "/docs", "frontend": f"index.html not found at {INDEX_HTML_PATH}"}

@app.get("/api")
async def api_info():
    """API 信息"""
    return {
        "message": "OpenCollab-Insight API",
        "docs": "/docs",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    # 使用字符串引用 'main:app' 以支持 reload
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
