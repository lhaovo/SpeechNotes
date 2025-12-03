#!/usr/bin/env python3
"""
设置MinIO存储桶为公开访问
支持手动配置MinIO连接信息
"""
import os
import sys
import json
import argparse
from getpass import getpass

# 添加项目路径
sys.path.append('.')

try:
    from minio import Minio
    from minio.error import S3Error
except ImportError as e:
    print(f"❌ 导入模块失败: {e}")
    print("请确保已安装依赖: pip install minio")
    sys.exit(1)

def get_minio_config_from_args() -> dict:
    """从命令行参数获取MinIO配置"""
    parser = argparse.ArgumentParser(
        description="设置MinIO存储桶为公开访问",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用命令行参数
  python3 setup_public_bucket.py --endpoint 172.16.1.8:9000 --bucket voice-audio --access-key root

  # 交互式输入
  python3 setup_public_bucket.py
        """
    )
    
    parser.add_argument("--endpoint", "-e", help="MinIO端点地址 (例如: 172.16.1.8:9000)")
    parser.add_argument("--access-key", "-a", help="MinIO访问密钥")
    parser.add_argument("--secret-key", "-s", help="MinIO秘密密钥")
    parser.add_argument("--bucket", "-b", help="存储桶名称")
    parser.add_argument("--secure", action="store_true", help="使用HTTPS连接")
    parser.add_argument("--test-url", "-t", help="测试公开访问的URL（可选）")
    
    args = parser.parse_args()
    
    config = {}
    if args.endpoint:
        config["endpoint"] = args.endpoint
    if args.access_key:
        config["access_key"] = args.access_key
    if args.secret_key:
        config["secret_key"] = args.secret_key
    if args.bucket:
        config["bucket"] = args.bucket
    if args.secure:
        config["secure"] = True
    if args.test_url:
        config["test_url"] = args.test_url
    
    return config

def get_minio_config_interactive() -> dict:
    """交互式获取MinIO配置"""
    print("=== MinIO配置信息 ===")
    print("请输入MinIO连接信息（直接回车使用默认值）\n")
    
    config = {}
    
    # 端点
    default_endpoint = "172.16.1.8:9000"
    endpoint = input(f"MinIO端点 [{default_endpoint}]: ").strip()
    config["endpoint"] = endpoint if endpoint else default_endpoint
    
    # 访问密钥
    access_key = input("访问密钥 (Access Key): ").strip()
    if not access_key:
        print("❌ 访问密钥不能为空")
        return None
    config["access_key"] = access_key
    
    # 秘密密钥
    secret_key = getpass("秘密密钥 (Secret Key): ").strip()
    if not secret_key:
        print("❌ 秘密密钥不能为空")
        return None
    config["secret_key"] = secret_key
    
    # 存储桶
    bucket = input("存储桶名称: ").strip()
    if not bucket:
        print("❌ 存储桶名称不能为空")
        return None
    config["bucket"] = bucket
    
    # 安全连接
    secure_input = input("使用HTTPS连接? (y/N): ").strip().lower()
    config["secure"] = secure_input in ["y", "yes", "是"]
    
    # 测试URL（可选）
    test_url = input("测试URL（可选，用于验证公开访问）: ").strip()
    if test_url:
        config["test_url"] = test_url
    
    return config

def create_minio_client(config: dict):
    """创建MinIO客户端"""
    endpoint = config["endpoint"]
    access_key = config["access_key"]
    secret_key = config["secret_key"]
    secure = config.get("secure", False)
    
    client = Minio(
        endpoint=endpoint,
        access_key=access_key,
        secret_key=secret_key,
        secure=secure
    )
    
    return client

def setup_public_bucket(config: dict):
    """设置存储桶为公开读取"""
    try:
        print("\n=== 设置MinIO存储桶为公开访问 ===\n")
        
        # 创建MinIO客户端
        client = create_minio_client(config)
        bucket_name = config["bucket"]
        
        # 测试连接
        try:
            if not client.bucket_exists(bucket_name):
                print(f"⚠️  存储桶 '{bucket_name}' 不存在，正在创建...")
                client.make_bucket(bucket_name)
                print(f"✅ 存储桶 '{bucket_name}' 创建成功")
            else:
                print(f"✅ 存储桶 '{bucket_name}' 已存在")
        except S3Error as e:
            print(f"❌ 连接MinIO失败: {e}")
            return False
        
        print(f"✅ MinIO连接成功: {config['endpoint']}")
        
        # 设置存储桶策略为公开读取
        bucket_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": "*",
                    "Action": "s3:GetObject",
                    "Resource": f"arn:aws:s3:::{bucket_name}/*"
                }
            ]
        }
        
        print(f"\n📋 存储桶: {bucket_name}")
        print("🔓 设置策略: 允许任何人读取文件")
        
        # 应用策略
        policy_json = json.dumps(bucket_policy)
        client.set_bucket_policy(bucket_name, policy_json)
        
        print("✅ 存储桶策略设置成功!")
        print("🌐 现在任何人都可以通过直接URL访问文件")
        
        # 显示访问URL格式
        protocol = "https" if config.get("secure", False) else "http"
        base_url = f"{protocol}://{config['endpoint']}/{bucket_name}"
        print(f"\n📝 访问URL格式: {base_url}/<文件路径>")
        
        return True
        
    except Exception as e:
        print(f"❌ 设置失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_public_access(config: dict):
    """测试公开访问"""
    test_url = config.get("test_url")
    if not test_url:
        # 如果没有提供测试URL，生成一个示例URL
        protocol = "https" if config.get("secure", False) else "http"
        bucket_name = config["bucket"]
        test_url = f"{protocol}://{config['endpoint']}/{bucket_name}/test/access_test.txt"
        print(f"\n⚠️  未提供测试URL，使用示例URL: {test_url}")
        print("   提示: 可以使用 --test-url 参数指定实际文件URL进行测试")
        return
    
    try:
        import requests
    except ImportError:
        print("⚠️  requests模块未安装，跳过测试")
        print(f"   可以手动测试URL: {test_url}")
        return
    
    print("\n=== 测试公开访问 ===")
    
    try:
        print(f"🔗 测试URL: {test_url}")
        response = requests.get(test_url, timeout=10)
        
        if response.status_code == 200:
            print("✅ 公开访问成功!")
            print(f"📊 文件大小: {len(response.content)} bytes")
            print("🎉 现在任何人都可以下载文件了!")
        else:
            print(f"❌ 访问失败: HTTP {response.status_code}")
            if response.text:
                print(f"错误信息: {response.text[:200]}")
            
    except Exception as e:
        print(f"❌ 测试异常: {e}")

def main():
    print("MinIO存储桶公开访问设置工具\n")
    
    # 尝试从命令行参数获取配置
    config = get_minio_config_from_args()
    
    # 如果命令行参数不完整，使用交互式输入
    required_fields = ["endpoint", "access_key", "secret_key", "bucket"]
    if not all(field in config for field in required_fields):
        print("📝 使用交互式配置（部分参数可通过命令行参数提供）\n")
        interactive_config = get_minio_config_interactive()
        if interactive_config is None:
            print("❌ 配置获取失败")
            sys.exit(1)
        
        # 合并配置（命令行参数优先）
        for key, value in interactive_config.items():
            if key not in config or not config[key]:
                config[key] = value
    
    # 验证必需字段
    for field in required_fields:
        if field not in config or not config[field]:
            print(f"❌ 缺少必需配置: {field}")
            sys.exit(1)
    
    # 显示配置摘要
    print("\n📋 配置摘要:")
    print(f"  MinIO端点: {config['endpoint']}")
    print(f"  存储桶: {config['bucket']}")
    print(f"  安全连接: {'是' if config.get('secure', False) else '否'}")
    print()
    
    # 设置公开访问
    if setup_public_bucket(config):
        # 测试公开访问
        test_public_access(config)
    else:
        print("❌ 设置失败，请检查MinIO服务器配置")
        sys.exit(1)

if __name__ == "__main__":
    main()
