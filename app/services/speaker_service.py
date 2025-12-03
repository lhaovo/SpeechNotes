"""
说话人分离服务模块
"""
import sys
import logging
import torch
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict

from ..core.config import settings

logger = logging.getLogger(__name__)

# 导入3D-Speaker的说话人分离模块
sys.path.append('../speakerlab')

class SpeakerDiarizationService:
    """说话人分离服务"""
    
    def __init__(self):
        self.diarization_pipeline = None
        # 创建线程池用于说话人分离任务
        self.executor = ThreadPoolExecutor(max_workers=settings.SPEAKER_DIARIZATION_THREAD_POOL_SIZE, thread_name_prefix="speaker-diarization")
        self._initialize_model()
        logger.info(f"说话人分离服务初始化完成，线程池大小: {settings.SPEAKER_DIARIZATION_THREAD_POOL_SIZE}")
    
    def _initialize_model(self):
        """初始化3D-Speaker说话人分离模型"""
        try:
            logger.info("正在加载3D-Speaker说话人分离模型...")
            
            # 检查CUDA环境并选择设备
            if torch.cuda.is_available():
                try:
                    device = torch.device("cuda")
                    test_tensor = torch.tensor([1.0]).to(device)
                    logger.info(f"CUDA可用，使用GPU: {torch.cuda.get_device_name(0)}")
                except Exception as cuda_error:
                    logger.warning(f"CUDA初始化失败，切换到CPU: {cuda_error}")
                    device = torch.device("cpu")
            else:
                logger.info("CUDA不可用，使用CPU")
                device = torch.device("cpu")
            
            # 创建3D-Speaker说话人分离管道
            from speakerlab.bin.infer_diarization import Diarization3Dspeaker
            
            self.diarization_pipeline = Diarization3Dspeaker(
                device=device,
                include_overlap=settings.ENABLE_OVERLAP,
                hf_access_token=settings.HF_ACCESS_TOKEN if settings.ENABLE_OVERLAP else None
            )
            
            logger.info(f"3D-Speaker模型已加载到设备: {device}")
            if settings.ENABLE_OVERLAP:
                logger.info("重叠检测已启用")
            else:
                logger.info("重叠检测已禁用")
            
        except Exception as e:
            logger.error(f"3D-Speaker模型加载失败: {e}")
            self.diarization_pipeline = None
    
    def is_model_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self.diarization_pipeline is not None
    
    def perform_diarization(self, audio_file_path: str) -> List[Dict]:
        """执行3D-Speaker说话人分离"""
        if not self.is_model_loaded():
            raise RuntimeError("3D-Speaker说话人分离模型未加载")
        
        try:
            logger.info(f"开始执行3D-Speaker说话人分离: {audio_file_path}")
            
            # 执行说话人分离
            diarization_result = self.diarization_pipeline(audio_file_path)
            
            # 转换结果格式
            segments = []
            for segment in diarization_result:
                start, end, speaker_id = segment
                segments.append({
                    "start": start,
                    "end": end,
                    "speaker": f"SPEAKER_{speaker_id:02d}"
                })
            
            logger.info(f"3D-Speaker说话人分离完成，检测到 {len(segments)} 个片段")
            return segments
            
        except Exception as e:
            logger.error(f"3D-Speaker说话人分离失败: {e}")
            raise
    
    async def perform_diarization_async(self, audio_file_path: str) -> List[Dict]:
        """异步执行3D-Speaker说话人分离"""
        if not self.is_model_loaded():
            raise RuntimeError("3D-Speaker说话人分离模型未加载")
        
        try:
            logger.info(f"开始异步执行3D-Speaker说话人分离: {audio_file_path}")
            
            # 在线程池中执行说话人分离
            loop = asyncio.get_event_loop()
            segments = await loop.run_in_executor(
                self.executor,
                self.perform_diarization,
                audio_file_path
            )
            
            logger.info(f"异步3D-Speaker说话人分离完成，检测到 {len(segments)} 个片段")
            return segments
            
        except Exception as e:
            logger.error(f"异步3D-Speaker说话人分离失败: {e}")
            raise
    
    def shutdown(self):
        """关闭线程池"""
        if self.executor:
            self.executor.shutdown(wait=True)

# 全局服务实例
speaker_service = SpeakerDiarizationService() 