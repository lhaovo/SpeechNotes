"""
存储提供者抽象接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, BinaryIO
from pathlib import Path

class StorageProvider(ABC):
    """存储提供者抽象接口"""
    
    @abstractmethod
    def upload_file(self, file_path: str, object_name: str) -> str:
        """上传文件，返回访问URL"""
        pass
    
    @abstractmethod
    def upload_data(self, data: bytes, object_name: str, content_type: str = "application/octet-stream") -> str:
        """上传数据，返回访问URL"""
        pass
    
    @abstractmethod
    def download_file(self, object_name: str, local_path: str):
        """下载文件到本地"""
        pass
    
    @abstractmethod
    def delete_file(self, object_name: str):
        """删除文件"""
        pass
    
    @abstractmethod
    def get_file_url(self, object_name: str, expires: int = 3600) -> str:
        """获取文件访问URL"""
        pass
    
    @abstractmethod
    def list_files(self, prefix: str = "") -> List[str]:
        """列出指定前缀的文件"""
        pass
    
    @abstractmethod
    def file_exists(self, object_name: str) -> bool:
        """检查文件是否存在"""
        pass
    
    @abstractmethod
    def get_file_size(self, object_name: str) -> int:
        """获取文件大小"""
        pass
    
    @abstractmethod
    def ensure_bucket_exists(self):
        """确保存储桶存在"""
        pass 