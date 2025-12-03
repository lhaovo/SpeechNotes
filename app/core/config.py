"""
配置管理模块
"""
import os
from typing import Optional
from pydantic import BaseModel

class StorageConfig(BaseModel):
    """存储配置基类"""
    provider_type: str  # "minio"
    bucket: str
    enable_dual_storage: bool = False

class MinIOConfig(BaseModel):
    """MinIO配置"""
    endpoint: str
    access_key: str
    secret_key: str
    secure: bool = False
    bucket: str

class Settings:
    """应用配置类"""
    
    # ASR服务配置（硅基流动SenseVoiceSmall）
    ASR_API_URL: str = os.getenv("ASR_API_URL", "https://api.siliconflow.cn/v1/audio/transcriptions")
    ASR_API_KEY: str = os.getenv("ASR_API_KEY", "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")  # 硅基流动API密钥
    ASR_MODEL: str = os.getenv("ASR_MODEL", "TeleAI/TeleSpeechASR")  # ASR模型名称
    
    # 3D-Speaker配置
    ENABLE_OVERLAP: bool = os.getenv("ENABLE_OVERLAP", "false").lower() == "true"
    HF_ACCESS_TOKEN: str = os.getenv("HF_ACCESS_TOKEN", "")
    
    # 音频处理配置
    MIN_SEGMENT_DURATION: float = 0.8
    MAX_SPEAKERS: int = 5
    MAX_GAP: float = 999999.0  # 默认极大值，全合并
    
    # 并发处理配置
    MAX_CONCURRENT_SEGMENTS: int = int(os.getenv("MAX_CONCURRENT_SEGMENTS", "20"))  # 最大并发处理片段数
    MAX_CONCURRENT_REQUESTS: int = int(os.getenv("MAX_CONCURRENT_REQUESTS", "20"))  # 最大并发HTTP请求数
    ASR_THREAD_POOL_SIZE: int = int(os.getenv("ASR_THREAD_POOL_SIZE", "10"))      # ASR线程池大小
    
    # 说话人分离并发配置
    SPEAKER_DIARIZATION_THREAD_POOL_SIZE: int = int(os.getenv("SPEAKER_DIARIZATION_THREAD_POOL_SIZE", "3"))  # 说话人分离线程池大小
    
    # 音频存储并发配置
    MAX_CONCURRENT_UPLOADS: int = int(os.getenv("MAX_CONCURRENT_UPLOADS", "10"))  # 最大并发上传数
    STORAGE_TIMEOUT: int = int(os.getenv("STORAGE_TIMEOUT", "60"))              # 存储超时时间（秒）
    
    # AI分析配置
    AI_ANALYSIS_BASE_URL: str = os.getenv("AI_ANALYSIS_BASE_URL", "https://api.deepseek.com/v1")
    AI_ANALYSIS_MODEL: str = os.getenv("AI_ANALYSIS_MODEL", "deepseek-chat")
    AI_ANALYSIS_API_KEY: str = os.getenv("AI_ANALYSIS_API_KEY", "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
    AI_ANALYSIS_TEMPERATURE: float = float(os.getenv("AI_ANALYSIS_TEMPERATURE", "0.7"))
    AI_ANALYSIS_MAX_TOKENS: int = int(os.getenv("AI_ANALYSIS_MAX_TOKENS", "8000"))
    
    # 存储配置
    STORAGE_PROVIDER: str = os.getenv("STORAGE_PROVIDER", "minio")
    ENABLE_AUDIO_STORAGE: bool = os.getenv("ENABLE_AUDIO_STORAGE", "false").lower() == "true"  # 是否启用音频存储功能，false时不会保存音频文件到存储服务
    URL_EXPIRES: int = int(os.getenv("URL_EXPIRES", "0"))  # URL过期时间(秒)，0表示永久不过期
    
    # MinIO配置
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "10.126.126.1:9000")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY", "root")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY", "password")
    MINIO_BUCKET: str = os.getenv("MINIO_BUCKET", "voice-audio")
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"
    
    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8379
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(levelname)s | %(asctime)s | %(message)s"
    
    def get_minio_config(self) -> MinIOConfig:
        """获取MinIO配置"""
        return MinIOConfig(
            endpoint=self.MINIO_ENDPOINT,
            access_key=self.MINIO_ACCESS_KEY,
            secret_key=self.MINIO_SECRET_KEY,
            secure=self.MINIO_SECURE,
            bucket=self.MINIO_BUCKET
        )

# 全局配置实例
settings = Settings() 