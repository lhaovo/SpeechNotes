"""
依赖注入模块
"""
from .routes import router

# 导出路由供主应用使用
__all__ = ["router"] 