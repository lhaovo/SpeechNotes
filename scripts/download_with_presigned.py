#!/usr/bin/env python3
"""
使用预签名URL下载文件
"""
import os
import sys
import requests
from pathlib import Path

# 添加项目路径
sys.path.append('.')

from app.core.config import settings
from app.services.storage_factory import StorageFactory

def download_with_presigned_url(url, output_path=None):
    """
    使用预签名URL下载文件
    """
    try:
        print(f"🔗 原始URL: {url}")
        
        # 解析URL获取对象名称
        from urllib.parse import urlparse
        parsed_url = urlparse(url)
        object_name = parsed_url.path.lstrip('/')
        
        # 移除存储桶名称前缀
        if object_name.startswith('voice-audio/'):
            object_name = object_name[12:]  # 移除 'voice-audio/' 前缀
        
        print(f"📁 对象名称: {object_name}")
        
        # 创建存储服务
        storage = StorageFactory.create_storage(settings)
        
        # 生成预签名URL（1小时过期）
        presigned_url = storage.get_file_url(object_name, expires=3600)
        print(f"🔐 预签名URL: {presigned_url}")
        
        # 下载文件
        print("⬇️  开始下载...")
        response = requests.get(presigned_url, stream=True, timeout=30)
        
        if response.status_code == 200:
            # 生成输出路径
            if output_path is None:
                file_name = Path(object_name).name
                output_path = f"downloaded_{file_name}"
            
            print(f"📁 输出文件: {output_path}")
            
            # 获取文件大小
            total_size = int(response.headers.get('content-length', 0))
            
            with open(output_path, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # 显示进度
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            print(f"\r📊 下载进度: {progress:.1f}% ({downloaded}/{total_size} bytes)", end='')
                        else:
                            print(f"\r📊 已下载: {downloaded} bytes", end='')
            
            print(f"\n✅ 下载完成!")
            print(f"📁 文件保存到: {output_path}")
            print(f"📊 文件大小: {os.path.getsize(output_path)} bytes")
            
            return output_path
            
        else:
            print(f"❌ 下载失败: HTTP {response.status_code}")
            print(f"错误信息: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ 下载异常: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    print("=== 预签名URL下载工具 ===\n")
    
    # 测试你提供的URL
    test_url = "http://172.16.1.8:9000/voice-audio/user_1/segments/20250923/015129_speaker_01_001.wav"
    
    print(f"🎯 测试URL: {test_url}")
    print()
    
    # 下载文件
    result = download_with_presigned_url(test_url)
    
    if result:
        print(f"\n🎉 下载成功! 文件已保存到: {result}")
        
        # 检查文件类型
        if result.endswith('.wav'):
            print("🎵 这是一个WAV音频文件")
            print("💡 你可以使用以下命令播放:")
            print(f"   aplay {result}")
            print(f"   或使用音频播放器打开")
    else:
        print("\n❌ 下载失败")

if __name__ == "__main__":
    main()
