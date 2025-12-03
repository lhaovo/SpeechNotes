"""
数据库服务层
"""
import logging
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, delete
from sqlalchemy.orm import selectinload

from ..models.database import AudioRecord
from ..models.schemas import AudioMetadata

logger = logging.getLogger(__name__)

class DatabaseService:
    """数据库服务类"""
    
    @staticmethod
    def _parse_datetime(dt_str: Optional[str]) -> datetime:
        """解析datetime字符串"""
        if not dt_str:
            return datetime.utcnow()
        try:
            if dt_str.endswith('Z'):
                return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
            else:
                return datetime.fromisoformat(dt_str)
        except:
            return datetime.utcnow()
    
    @staticmethod
    async def save_audio_record(
        db: AsyncSession,
        metadata: AudioMetadata,
        full_text: Optional[str] = None,
        origin_audio_file: Optional[str] = None
    ) -> AudioRecord:
        """保存音频处理记录"""
        try:
            # 检查是否已存在
            result = await db.execute(
                select(AudioRecord).where(AudioRecord.session_id == metadata.session_id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                # 更新现有记录
                existing.user_id = metadata.user_id
                existing.file_name = metadata.file_name
                existing.file_size = metadata.file_size
                existing.duration = metadata.duration
                existing.speaker_count = metadata.speaker_count
                existing.segments_count = metadata.segments_count
                existing.overlap_detected = metadata.overlap_detected
                existing.upload_time = DatabaseService._parse_datetime(metadata.upload_time)
                existing.segments = metadata.segments
                existing.storage_info = metadata.storage.dict() if metadata.storage else None
                existing.processing_config = metadata.processing_config
                existing.quality_metrics = metadata.quality_metrics
                existing.business_tags = metadata.business_tags
                existing.full_text = full_text
                existing.origin_audio_file = origin_audio_file
                existing.updated_at = datetime.utcnow()
                record = existing
            else:
                # 创建新记录
                record = AudioRecord(
                    session_id=metadata.session_id,
                    user_id=metadata.user_id,
                    file_name=metadata.file_name,
                    file_size=metadata.file_size,
                    duration=metadata.duration,
                    speaker_count=metadata.speaker_count,
                    segments_count=metadata.segments_count,
                    overlap_detected=metadata.overlap_detected,
                    upload_time=DatabaseService._parse_datetime(metadata.upload_time),
                    segments=metadata.segments,
                    storage_info=metadata.storage.dict() if metadata.storage else None,
                    processing_config=metadata.processing_config,
                    quality_metrics=metadata.quality_metrics,
                    business_tags=metadata.business_tags,
                    full_text=full_text,
                    origin_audio_file=origin_audio_file
                )
                db.add(record)
            
            await db.commit()
            await db.refresh(record)
            logger.info(f"保存音频记录成功: session_id={metadata.session_id}")
            return record
        except Exception as e:
            await db.rollback()
            logger.error(f"保存音频记录失败: {e}")
            raise
    
    @staticmethod
    async def get_audio_record(
        db: AsyncSession,
        session_id: str
    ) -> Optional[AudioRecord]:
        """根据session_id获取音频记录"""
        try:
            result = await db.execute(
                select(AudioRecord).where(AudioRecord.session_id == session_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"获取音频记录失败: {e}")
            raise
    
    @staticmethod
    async def get_audio_records_by_user(
        db: AsyncSession,
        user_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[AudioRecord]:
        """根据user_id获取音频记录列表（分页）"""
        try:
            result = await db.execute(
                select(AudioRecord)
                .where(AudioRecord.user_id == user_id)
                .order_by(desc(AudioRecord.created_at))
                .offset(skip)
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"获取用户音频记录列表失败: {e}")
            raise
    
    @staticmethod
    async def count_audio_records_by_user(
        db: AsyncSession,
        user_id: str
    ) -> int:
        """统计用户的音频记录数量"""
        try:
            result = await db.execute(
                select(func.count(AudioRecord.id)).where(AudioRecord.user_id == user_id)
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计用户音频记录数量失败: {e}")
            raise
    
    @staticmethod
    async def update_ai_analysis(
        db: AsyncSession,
        session_id: str,
        analysis_result: str
    ) -> Optional[AudioRecord]:
        """更新AI分析结果"""
        try:
            result = await db.execute(
                select(AudioRecord).where(AudioRecord.session_id == session_id)
            )
            record = result.scalar_one_or_none()
            if record:
                record.ai_analysis_result = analysis_result
                record.ai_analysis_time = datetime.utcnow()
                await db.commit()
                await db.refresh(record)
                logger.info(f"更新AI分析结果成功: session_id={session_id}")
            return record
        except Exception as e:
            await db.rollback()
            logger.error(f"更新AI分析结果失败: {e}")
            raise
    
    @staticmethod
    async def delete_audio_record(
        db: AsyncSession,
        session_id: str
    ) -> bool:
        """删除音频记录"""
        try:
            result = await db.execute(
                delete(AudioRecord).where(AudioRecord.session_id == session_id)
            )
            await db.commit()
            deleted_count = result.rowcount
            if deleted_count > 0:
                logger.info(f"删除音频记录成功: session_id={session_id}")
                return True
            return False
        except Exception as e:
            await db.rollback()
            logger.error(f"删除音频记录失败: {e}")
            raise

# 创建全局实例
database_service = DatabaseService()

