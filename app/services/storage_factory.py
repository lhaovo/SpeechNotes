"""
存储提供者工厂
"""
import logging
from typing import Optional, Tuple

from ..core.storage import StorageProvider
from ..core.config import Settings, MinIOConfig
from ..core.exceptions import StorageProviderError
from .minio_storage import MinIOStorageProvider

logger = logging.getLogger(__name__)

class StorageFactory:
    """存储提供者工厂类"""
    
    @staticmethod
    def create_storage(settings: Settings) -> StorageProvider:
        """创建单个存储提供者"""
        if settings.STORAGE_PROVIDER == "minio":
            minio_config = settings.get_minio_config()
            return MinIOStorageProvider(minio_config)
        else:
            raise StorageProviderError(f"不支持的存储提供者: {settings.STORAGE_PROVIDER}")
    
    @staticmethod
    def create_dual_storage(settings: Settings) -> Tuple[StorageProvider, Optional[StorageProvider]]:
        """创建双存储提供者（主存储 + 可选备份存储）"""
        primary = StorageFactory.create_storage(settings)
        
        # 如果配置了备份存储，创建备份提供者
        backup = None
        if hasattr(settings, 'BACKUP_STORAGE_PROVIDER') and settings.BACKUP_STORAGE_PROVIDER:
            if settings.BACKUP_STORAGE_PROVIDER == "minio":
                minio_config = settings.get_minio_config()
                backup = MinIOStorageProvider(minio_config)
        
        return primary, backup 