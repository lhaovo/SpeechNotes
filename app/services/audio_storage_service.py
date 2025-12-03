"""
音频存储管理服务
"""
import os
import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from ..core.storage import StorageProvider
from ..core.config import settings
from ..core.exceptions import StorageError, FileUploadError

logger = logging.getLogger(__name__)

class AudioStorageService:
    """音频存储管理服务"""
    
    def __init__(self, storage_provider: StorageProvider):
        self.storage = storage_provider
        self.bucket = settings.MINIO_BUCKET
        
    def _generate_user_date_based_path(self, user_id: str, file_type: str, 
                                     date: str, time: str, filename: str = None, 
                                     original_extension: str = None) -> str:
        """生成基于用户ID和日期的文件路径"""
        if file_type == "original":
            if original_extension:
                ext = original_extension if original_extension.startswith('.') else f'.{original_extension}'
            else:
                ext = '.wav'
            return f"user_{user_id}/original/{date}/{time}_{filename or 'original'}{ext}"
        elif file_type == "segment":
            return f"user_{user_id}/segments/{date}/{time}_speaker_{filename}.wav"
        elif file_type == "metadata":
            return f"user_{user_id}/metadata/{date}/{time}.json"
        else:
            raise ValueError(f"不支持的文件类型: {file_type}")
    
    def _generate_date_time(self) -> Tuple[str, str]:
        """生成日期和时间"""
        now = datetime.now()
        date = now.strftime("%Y%m%d")
        time = now.strftime("%H%M%S")
        return date, time
    
    def save_original_audio(self, audio_file_path: str, user_id: str, 
                           original_filename: str = None) -> str:
        """保存原始音频到用户日期目录（保持原始格式）"""
        try:
            if not os.path.exists(audio_file_path):
                raise FileUploadError(f"音频文件不存在: {audio_file_path}")
            
            date, time = self._generate_date_time()
            filename = original_filename or "original"
            original_extension = None
            
            if original_filename:
                # 保留原始文件扩展名
                path_obj = Path(original_filename)
                filename = path_obj.stem
                original_extension = path_obj.suffix
            else:
                # 如果没有提供原始文件名，从文件路径获取扩展名
                path_obj = Path(audio_file_path)
                original_extension = path_obj.suffix
            
            object_name = self._generate_user_date_based_path(
                user_id, "original", date, time, filename, original_extension
            )
            
            # 上传到存储
            url = self.storage.upload_file(audio_file_path, object_name)
            logger.info(f"原始音频保存成功: {audio_file_path} -> {object_name}")
            
            return url
            
        except Exception as e:
            logger.error(f"保存原始音频失败: {e}")
            raise FileUploadError(f"保存原始音频失败: {e}")
    
    def save_speaker_segments(self, segment_files: List[str], user_id: str, 
                             session_timestamp: str = None) -> List[str]:
        """保存说话人片段到用户日期目录"""
        try:
            if not segment_files:
                logger.warning("没有说话人片段需要保存")
                return []
            
            # 使用提供的session_timestamp或生成新的
            if session_timestamp:
                date = session_timestamp[:8]  # YYYYMMDD
                time = session_timestamp[9:15]  # HHMMSS
            else:
                date, time = self._generate_date_time()
            
            urls = []
            for i, segment_file in enumerate(segment_files):
                if not os.path.exists(segment_file):
                    logger.warning(f"说话人片段文件不存在: {segment_file}")
                    continue
                
                speaker_id = f"{i+1:02d}"
                segment_id = f"{i+1:03d}"
                
                object_name = self._generate_user_date_based_path(
                    user_id, "segment", date, time, 
                    f"{speaker_id}_{segment_id}"
                )
                
                # 上传到存储
                url = self.storage.upload_file(segment_file, object_name)
                urls.append(url)
                logger.info(f"说话人片段保存成功: {segment_file} -> {object_name}")
            
            logger.info(f"保存了 {len(urls)} 个说话人片段")
            return urls
            
        except Exception as e:
            logger.error(f"保存说话人片段失败: {e}")
            raise FileUploadError(f"保存说话人片段失败: {e}")
    
    async def save_speaker_segments_async(self, segment_files: List[str], user_id: str, 
                                        session_timestamp: str = None) -> List[str]:
        """异步并发保存说话人片段到用户日期目录"""
        try:
            if not segment_files:
                logger.warning("没有说话人片段需要保存")
                return []
            
            # 使用提供的session_timestamp或生成新的
            if session_timestamp:
                date = session_timestamp[:8]  # YYYYMMDD
                time = session_timestamp[9:15]  # HHMMSS
            else:
                date, time = self._generate_date_time()
            
            async def upload_single_segment(segment_data):
                """上传单个片段"""
                i, segment_file = segment_data
                
                if not os.path.exists(segment_file):
                    logger.warning(f"说话人片段文件不存在: {segment_file}")
                    return None
                
                speaker_id = f"{i+1:02d}"
                segment_id = f"{i+1:03d}"
                
                object_name = self._generate_user_date_based_path(
                    user_id, "segment", date, time, 
                    f"{speaker_id}_{segment_id}"
                )
                
                try:
                    # 在线程池中执行同步上传操作
                    loop = asyncio.get_event_loop()
                    url = await loop.run_in_executor(
                        None, 
                        self.storage.upload_file, 
                        segment_file, 
                        object_name
                    )
                    logger.info(f"说话人片段保存成功: {segment_file} -> {object_name}")
                    return url
                except Exception as e:
                    logger.error(f"上传片段失败 {segment_file}: {e}")
                    return None
            
            # 限制并发数量
            semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_UPLOADS)
            
            async def upload_with_limit(segment_data):
                async with semaphore:
                    return await upload_single_segment(segment_data)
            
            # 并发上传所有片段
            upload_tasks = [
                upload_with_limit((i, segment_file))
                for i, segment_file in enumerate(segment_files)
            ]
            
            # 等待所有上传完成
            urls = await asyncio.gather(*upload_tasks, return_exceptions=True)
            
            # 过滤掉失败的结果
            successful_urls = [url for url in urls if url is not None and not isinstance(url, Exception)]
            
            logger.info(f"并发保存了 {len(successful_urls)} 个说话人片段")
            return successful_urls
            
        except Exception as e:
            logger.error(f"并发保存说话人片段失败: {e}")
            raise FileUploadError(f"并发保存说话人片段失败: {e}")
    
    def save_metadata(self, metadata: dict, user_id: str, 
                     session_timestamp: str = None) -> str:
        """保存元数据到用户日期目录"""
        try:
            # 使用提供的session_timestamp或生成新的
            if session_timestamp:
                date = session_timestamp[:8]  # YYYYMMDD
                time = session_timestamp[9:15]  # HHMMSS
            else:
                date, time = self._generate_date_time()
            
            object_name = self._generate_user_date_based_path(
                user_id, "metadata", date, time
            )
            
            # 添加存储信息到元数据
            metadata["storage"] = {
                "bucket": self.bucket,
                "storage_provider": settings.STORAGE_PROVIDER,
                "object_name": object_name,
                "timestamp": f"{date}_{time}"
            }
            
            # 转换为JSON并上传
            metadata_json = json.dumps(metadata, ensure_ascii=False, indent=2)
            url = self.storage.upload_data(
                metadata_json.encode('utf-8'), 
                object_name, 
                "application/json"
            )
            
            logger.info(f"元数据保存成功: {object_name}")
            return url
            
        except Exception as e:
            logger.error(f"保存元数据失败: {e}")
            raise FileUploadError(f"保存元数据失败: {e}")
    
    def get_user_files(self, user_id: str, file_type: str = None) -> List[Dict]:
        """获取指定用户的所有文件，返回详细信息"""
        try:
            prefix = f"user_{user_id}/"
            if file_type:
                prefix += f"{file_type}/"
            
            file_paths = self.storage.list_files(prefix=prefix)
            files = []
            
            for file_path in file_paths:
                try:
                    # 从文件路径提取文件名
                    file_name = file_path.split('/')[-1]
                    
                    # 获取文件URL
                    file_url = self.storage.get_file_url(file_path, expires=settings.URL_EXPIRES if settings.URL_EXPIRES > 0 else None)
                    
                    # 获取文件大小
                    file_size = self.storage.get_file_size(file_path)
                    
                    # 获取文件修改时间
                    try:
                        if hasattr(self.storage, 'client') and hasattr(self.storage, 'bucket'):
                            stat = self.storage.client.stat_object(self.storage.bucket, file_path)
                            created_at = stat.last_modified.isoformat() if hasattr(stat, 'last_modified') and stat.last_modified else None
                        else:
                            created_at = None
                    except Exception:
                        created_at = None
                    
                    files.append({
                        "file_name": file_name,
                        "file_path": file_path,
                        "file_url": file_url,
                        "file_size": file_size,
                        "created_at": created_at
                    })
                except Exception as e:
                    logger.warning(f"处理文件 {file_path} 失败: {e}")
                    continue
            
            logger.debug(f"获取用户 {user_id} 的 {file_type or '所有'} 文件: {len(files)} 个")
            return files
            
        except Exception as e:
            logger.error(f"获取用户文件失败: {e}")
            return []
    
    def get_user_storage_summary(self, user_id: str) -> Dict:
        """获取用户存储摘要"""
        try:
            user_prefix = f"user_{user_id}/"
            
            # 统计各类型文件数量
            original_files = self.storage.list_files(prefix=f"{user_prefix}original/")
            segment_files = self.storage.list_files(prefix=f"{user_prefix}segments/")
            metadata_files = self.storage.list_files(prefix=f"{user_prefix}metadata/")
            
            # 计算总大小
            total_size = 0
            for file_path in original_files + segment_files + metadata_files:
                try:
                    total_size += self.storage.get_file_size(file_path)
                except Exception:
                    continue
            
            return {
                "user_id": user_id,
                "original_count": len(original_files),
                "segment_count": len(segment_files),
                "metadata_count": len(metadata_files),
                "total_files": len(original_files) + len(segment_files) + len(metadata_files),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2)
            }
            
        except Exception as e:
            logger.error(f"获取用户存储摘要失败: {e}")
            return {"user_id": user_id, "error": str(e)}
    
    def delete_user_data(self, user_id: str) -> bool:
        """删除指定用户的所有数据"""
        try:
            user_files = self.get_user_files(user_id)
            if not user_files:
                logger.info(f"用户 {user_id} 没有数据需要删除")
                return True
            
            deleted_count = 0
            for file_path in user_files:
                try:
                    self.storage.delete_file(file_path)
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"删除文件失败 {file_path}: {e}")
            
            logger.info(f"删除用户 {user_id} 的数据: {deleted_count}/{len(user_files)} 个文件")
            return deleted_count == len(user_files)
            
        except Exception as e:
            logger.error(f"删除用户数据失败: {e}")
            return False
    
    def cleanup_temp_files(self, file_paths: List[str]):
        """清理临时文件"""
        cleaned_count = 0
        failed_count = 0
        
        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    cleaned_count += 1
            except Exception as e:
                logger.warning(f"清理临时文件失败 {file_path}: {e}")
                failed_count += 1
        
        if cleaned_count > 0 or failed_count > 0:
            logger.debug(f"临时文件清理完成: 成功清理 {cleaned_count} 个文件，失败 {failed_count} 个文件") 