"""
MinIO存储提供者实现
"""
import os
import logging
from typing import List
from minio import Minio
from minio.error import S3Error

from ..core.storage import StorageProvider
from ..core.config import MinIOConfig, settings
from ..core.exceptions import StorageProviderError, StorageError

logger = logging.getLogger(__name__)

class MinIOStorageProvider(StorageProvider):
    """MinIO存储提供者实现"""
    
    def __init__(self, config: MinIOConfig):
        self.config = config
        self.client = Minio(
            endpoint=config.endpoint,
            access_key=config.access_key,
            secret_key=config.secret_key,
            secure=config.secure
        )
        self.bucket = config.bucket
        self._ensure_bucket_exists()
        logger.info(f"MinIO存储提供者初始化完成: {config.endpoint}")
    
    def _ensure_bucket_exists(self):
        """确保存储桶存在"""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"创建MinIO存储桶: {self.bucket}")
            else:
                logger.info(f"MinIO存储桶已存在: {self.bucket}")
        except S3Error as e:
            raise StorageProviderError(f"MinIO存储桶操作失败: {e}")
    
    def upload_file(self, file_path: str, object_name: str) -> str:
        """上传文件，返回访问URL"""
        try:
            if not os.path.exists(file_path):
                raise StorageError(f"文件不存在: {file_path}")
            
            # 获取文件大小
            file_size = os.path.getsize(file_path)
            
            # 上传文件
            with open(file_path, 'rb') as file_data:
                self.client.put_object(
                    self.bucket, object_name, file_data, file_size
                )
            
            logger.info(f"文件上传成功: {file_path} -> {object_name}")
            expires = settings.URL_EXPIRES if settings.URL_EXPIRES > 0 else None
            return self.get_file_url(object_name, expires)
            
        except S3Error as e:
            raise StorageError(f"MinIO文件上传失败: {e}")
        except Exception as e:
            raise StorageError(f"文件上传异常: {e}")
    
    def upload_data(self, data: bytes, object_name: str, content_type: str = "application/octet-stream") -> str:
        """上传数据，返回访问URL"""
        try:
            from io import BytesIO
            
            # 上传数据
            data_stream = BytesIO(data)
            self.client.put_object(
                self.bucket, object_name, data_stream, len(data),
                content_type=content_type
            )
            
            logger.info(f"数据上传成功: {object_name} ({len(data)} bytes)")
            expires = settings.URL_EXPIRES if settings.URL_EXPIRES > 0 else None
            return self.get_file_url(object_name, expires)
            
        except S3Error as e:
            raise StorageError(f"MinIO数据上传失败: {e}")
        except Exception as e:
            raise StorageError(f"数据上传异常: {e}")
    
    def download_file(self, object_name: str, local_path: str):
        """下载文件到本地"""
        try:
            # 确保本地目录存在
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # 下载文件
            self.client.fget_object(self.bucket, object_name, local_path)
            logger.info(f"文件下载成功: {object_name} -> {local_path}")
            
        except S3Error as e:
            raise StorageError(f"MinIO文件下载失败: {e}")
        except Exception as e:
            raise StorageError(f"文件下载异常: {e}")
    
    def delete_file(self, object_name: str):
        """删除文件"""
        try:
            self.client.remove_object(self.bucket, object_name)
            logger.info(f"文件删除成功: {object_name}")
            
        except S3Error as e:
            raise StorageError(f"MinIO文件删除失败: {e}")
        except Exception as e:
            raise StorageError(f"文件删除异常: {e}")
    
    def get_file_url(self, object_name: str, expires: int = None) -> str:
        """获取文件访问URL"""
        try:
            if expires is None:
                # 永久不过期的URL（直接访问URL）
                url = f"{'https' if self.config.secure else 'http'}://{self.config.endpoint}/{self.bucket}/{object_name}"
                return url
            else:
                from datetime import timedelta
                
                # 将秒数转换为timedelta对象
                expires_timedelta = timedelta(seconds=expires)
                
                # 生成预签名URL
                url = self.client.presigned_get_object(
                    self.bucket, object_name, expires=expires_timedelta
                )
                return url
            
        except S3Error as e:
            raise StorageError(f"MinIO生成URL失败: {e}")
        except Exception as e:
            raise StorageError(f"生成URL异常: {e}")
    
    def list_files(self, prefix: str = "") -> List[str]:
        """列出指定前缀的文件"""
        try:
            objects = self.client.list_objects(self.bucket, prefix=prefix, recursive=True)
            file_list = [obj.object_name for obj in objects]
            logger.debug(f"列出文件: {prefix} -> {len(file_list)} 个文件")
            return file_list
            
        except S3Error as e:
            raise StorageError(f"MinIO列出文件失败: {e}")
        except Exception as e:
            raise StorageError(f"列出文件异常: {e}")
    
    def file_exists(self, object_name: str) -> bool:
        """检查文件是否存在"""
        try:
            self.client.stat_object(self.bucket, object_name)
            return True
        except S3Error:
            return False
        except Exception as e:
            logger.warning(f"检查文件存在性异常: {e}")
            return False
    
    def get_file_size(self, object_name: str) -> int:
        """获取文件大小"""
        try:
            stat = self.client.stat_object(self.bucket, object_name)
            return stat.size
        except S3Error as e:
            raise StorageError(f"MinIO获取文件大小失败: {e}")
        except Exception as e:
            raise StorageError(f"获取文件大小异常: {e}")
    
    def ensure_bucket_exists(self):
        """确保存储桶存在"""
        self._ensure_bucket_exists() 