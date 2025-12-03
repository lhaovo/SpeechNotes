#!/usr/bin/env python3
"""
快速启动脚本
支持本地开发和Docker环境
"""
import os
import uvicorn
import logging
from pathlib import Path
from dotenv import load_dotenv

# 在导入应用之前先加载.env文件
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    load_dotenv(env_path)
    print(f"✅ 已加载环境变量文件: {env_path}")
else:
    print(f"⚠️  未找到.env文件: {env_path}")

# 在导入应用之前先设置日志配置
from app.core.logging import setup_logging
from app.core.config import settings

def is_docker_environment():
    """检测是否在Docker环境中运行"""
    return os.path.exists('/.dockerenv') or os.environ.get('DOCKER_ENV') == 'true'

if __name__ == "__main__":
    # 设置应用日志配置（必须在导入应用之前）
    setup_logging()
    
    # 检测环境并调整配置
    if is_docker_environment():
        print("🐳 检测到Docker环境，禁用热重载")
        reload_enabled = False
    else:
        print("💻 本地开发环境，启用热重载")
        reload_enabled = True
    
    print(f"🚀 服务启动中...")
    print(f"📍 服务地址: http://{settings.HOST}:{settings.PORT}")
    print(f"📚 API文档: http://{settings.HOST}:{settings.PORT}/docs")
    print(f"💚 健康检查: http://{settings.HOST}:{settings.PORT}/health")
    print(f"🔍 日志级别: {settings.LOG_LEVEL}")
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=reload_enabled,  # 根据环境自动调整
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    ) 