"""
日志配置模块
"""
import logging
import sys
from .config import settings

def setup_logging():
    """设置日志配置"""
    # 清除现有的处理器
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 设置根日志级别
    root_logger.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    
    # 创建格式化器
    formatter = logging.Formatter(
        fmt=settings.LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    
    # 添加处理器到根日志器
    root_logger.addHandler(console_handler)
    
    # 设置特定模块的日志级别
    logging.getLogger("uvicorn").setLevel(logging.DEBUG)
    logging.getLogger("uvicorn.access").setLevel(logging.DEBUG)
    logging.getLogger("uvicorn.error").setLevel(logging.DEBUG)
    logging.getLogger("fastapi").setLevel(logging.DEBUG)
    
    # 确保所有模块都能看到DEBUG日志
    logging.getLogger("app").setLevel(logging.DEBUG)
    logging.getLogger("app.services").setLevel(logging.DEBUG)
    logging.getLogger("app.api").setLevel(logging.DEBUG)
    logging.getLogger("app.core").setLevel(logging.DEBUG)
    
    print(f"🔍 日志配置完成 - 级别: {settings.LOG_LEVEL}")

def get_logger(name: str) -> logging.Logger:
    """获取指定名称的logger"""
    logger = logging.getLogger(name)
    # 确保logger级别不高于根日志器
    if logger.level > logging.DEBUG:
        logger.setLevel(logging.DEBUG)
    return logger 