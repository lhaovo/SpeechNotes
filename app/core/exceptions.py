"""
自定义异常模块
"""
from fastapi import HTTPException

class AudioProcessingError(HTTPException):
    """音频处理异常"""
    def __init__(self, detail: str):
        super().__init__(status_code=500, detail=f"音频处理失败: {detail}")

class ModelNotLoadedError(HTTPException):
    """模型未加载异常"""
    def __init__(self):
        super().__init__(status_code=503, detail="3D-Speaker说话人分离模型未加载")

class UnsupportedAudioFormatError(HTTPException):
    """不支持的音频格式异常"""
    def __init__(self):
        super().__init__(status_code=400, detail="不支持的音频格式，请使用wav, mp3, m4a或flac格式")

class StorageError(HTTPException):
    """存储操作异常"""
    def __init__(self, detail: str):
        super().__init__(status_code=500, detail=f"存储操作失败: {detail}")

class StorageProviderError(HTTPException):
    """存储提供者异常"""
    def __init__(self, detail: str):
        super().__init__(status_code=503, detail=f"存储提供者错误: {detail}")

class FileUploadError(HTTPException):
    """文件上传异常"""
    def __init__(self, detail: str):
        super().__init__(status_code=500, detail=f"文件上传失败: {detail}") 