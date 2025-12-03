"""
说话人识别和语音转文字 FastAPI 服务
基于3D-Speaker的说话人分离和硅基流动SenseVoiceSmall ASR模型
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .core.logging import setup_logging
from .api.routes import router
from .core.database import init_db

# 设置日志
setup_logging()

# 创建FastAPI应用
app = FastAPI(
    title="说话人识别与语音转文字服务",
    description="话人分离和语音识别服务",
    version="2.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/app", StaticFiles(directory=frontend_path, html=True), name="frontend")

# 注册路由
app.include_router(router)

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库和存储服务"""
    try:
        await init_db()
        print("✅ 数据库初始化成功")
    except Exception as e:
        print(f"⚠️ 数据库初始化失败: {e}")
    
    # 初始化音频存储服务
    from .api.routes import init_audio_storage_service
    init_audio_storage_service()

if __name__ == "__main__":
    from .core.config import settings
    uvicorn.run(app, host=settings.HOST, port=settings.PORT) 