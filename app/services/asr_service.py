"""
语音识别服务模块
"""
import os
import logging
import requests
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from ..core.config import settings

logger = logging.getLogger(__name__)

class ASRService:
    """语音识别服务"""
    
    def __init__(self):
        self.api_url = settings.ASR_API_URL
        self.api_key = settings.ASR_API_KEY
        self.model = settings.ASR_MODEL
        # 创建线程池用于CPU密集型任务
        self.executor = ThreadPoolExecutor(max_workers=settings.ASR_THREAD_POOL_SIZE, thread_name_prefix="asr")
        if not self.api_key:
            logger.warning("ASR API Key未配置，请设置ASR_API_KEY环境变量")
        logger.info(f"ASR服务初始化完成，使用硅基流动SenseVoiceSmall ASR。API地址: {self.api_url}, 模型: {self.model}, 线程池大小: {settings.ASR_THREAD_POOL_SIZE}")
    
    def transcribe_audio(self, audio_file_path: str, lang: str = "auto") -> str:
        """使用硅基流动SenseVoiceSmall ASR服务进行语音识别"""
        if not self.api_key:
            logger.error("ASR API Key未配置，无法调用硅基流动API")
            return "[转录失败: API Key未配置]"
        
        logger.info(f"开始ASR转录，使用模型: {self.model}, API地址: {self.api_url}, 音频文件: {os.path.basename(audio_file_path)}")
        
        try:
            # 构建请求头
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # 打开文件并构建表单数据
            audio_file = open(audio_file_path, 'rb')
            try:
                files = {
                    'file': (os.path.basename(audio_file_path), audio_file, 'audio/wav')
                }
                data = {
                    'model': self.model
                }
                
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    # 硅基流动API返回格式：{"text": "转录文本"}
                    if isinstance(result, dict) and "text" in result:
                        return result["text"]
                    else:
                        logger.warning(f"硅基流动API响应格式异常: {result}")
                        return str(result)
                else:
                    logger.error(f"硅基流动ASR API调用失败: {response.status_code} - {response.text}")
                    return f"[转录失败: {response.status_code}]"
            finally:
                audio_file.close()
                    
        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            return f"[转录错误: {str(e)}]"
    
    async def transcribe_audio_async(self, audio_file_path: str, lang: str = "auto") -> str:
        """异步进行语音识别"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self.transcribe_audio,
            audio_file_path,
            lang
        )
    
    def shutdown(self):
        """关闭线程池"""
        if self.executor:
            self.executor.shutdown(wait=True)

# 全局服务实例
asr_service = ASRService() 