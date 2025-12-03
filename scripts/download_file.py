#!/usr/bin/env python3
"""
文件下载脚本
从MinIO存储下载文件
"""
import os
import sys
import requests
from pathlib import Path
from urllib.parse import urlparse

def download_file(url, output_path=None):
    """
    下载文件
    
    Args:
        url: 文件URL
        output_path: 输出路径，如果为None则自动生成
    """
    try:
        print(f"🔗 下载URL: {url}")
        
        # 解析URL
        parsed_url = urlparse(url)
        file_name = Path(parsed_url.path).name
        
        # 生成输出路径
        if output_path is None:
            output_path = f"downloaded_{file_name}"
        
        print(f"📁 输出文件: {output_path}")
        
        # 下载文件
        print("⬇️  开始下载...")
        response = requests.get(url, stream=True, timeout=30)
        
        if response.status_code == 200:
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
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络错误: {e}")
        return None
    except Exception as e:
        print(f"❌ 下载异常: {e}")
        return None

def main():
    print("=== 文件下载工具 ===\n")
    
    # 获取URL
    url = input("请输入文件URL: ").strip()
    
    if not url:
        print("❌ 请输入有效的URL")
        return
    
    # 获取输出路径
    output_path = input("请输入保存路径 (按Enter使用默认): ").strip()
    if not output_path:
        output_path = None
    
    print()
    
    # 下载文件
    result = download_file(url, output_path)
    
    if result:
        print(f"\n🎉 下载成功! 文件已保存到: {result}")
        
        # 检查文件类型
        if result.endswith('.wav'):
            print("🎵 这是一个WAV音频文件")
            print("💡 你可以使用以下命令播放:")
            print(f"   aplay {result}")
            print(f"   或使用音频播放器打开")
        elif result.endswith(('.mp3', '.m4a', '.flac', '.aac')):
            print("🎵 这是一个音频文件")
            print("💡 你可以使用音频播放器打开")
        else:
            print("📄 这是一个普通文件")
    else:
        print("\n❌ 下载失败")

if __name__ == "__main__":
    main()
