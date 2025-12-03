# 管理脚本

这个文件夹包含了项目的各种管理脚本和工具。

## 脚本列表

### 存储管理
- **`setup_public_bucket.py`** - 设置MinIO存储桶为公开访问
  - 用途：允许任何人下载存储桶中的文件，无需认证
  - 支持手动配置MinIO连接信息，不依赖项目配置文件
  - 使用方式：
    ```bash
    # 方式1: 交互式输入（推荐用于手动操作）
    python3 scripts/setup_public_bucket.py
    
    # 方式2: 命令行参数（推荐用于自动化）
    python3 scripts/setup_public_bucket.py \
      --endpoint 172.16.1.8:9000 \
      --bucket voice-audio \
      --access-key root \
      --secret-key password
    
    # 方式3: 部分参数（缺少的会提示交互输入）
    python3 scripts/setup_public_bucket.py \
      --endpoint 172.16.1.8:9000 \
      --bucket voice-audio
    
    # 使用HTTPS连接
    python3 scripts/setup_public_bucket.py \
      --endpoint minio.example.com:9000 \
      --bucket voice-audio \
      --access-key root \
      --secret-key password \
      --secure
    
    # 指定测试URL验证公开访问
    python3 scripts/setup_public_bucket.py \
      --endpoint 172.16.1.8:9000 \
      --bucket voice-audio \
      --access-key root \
      --secret-key password \
      --test-url http://172.16.1.8:9000/voice-audio/test/file.wav
    ```
  - 参数说明：
    - `--endpoint, -e`: MinIO端点地址（例如: 172.16.1.8:9000）
    - `--access-key, -a`: MinIO访问密钥
    - `--secret-key, -s`: MinIO秘密密钥
    - `--bucket, -b`: 存储桶名称
    - `--secure`: 使用HTTPS连接（可选）
    - `--test-url, -t`: 测试公开访问的URL（可选）
  - 功能：
    - 自动创建存储桶（如果不存在）
    - 设置存储桶策略为公开读取
    - 支持测试公开访问功能

### 文件下载
- **`download_file.py`** - 直接下载文件工具
  - 用途：通过URL直接下载文件
  - 运行：`python3 scripts/download_file.py`

- **`download_with_presigned.py`** - 使用预签名URL下载文件
  - 用途：当直接访问被拒绝时，使用预签名URL下载
  - 运行：`python3 scripts/download_with_presigned.py`

### 音频处理
- **`audio_enhance.py`** - 音频增强预处理脚本
  - 用途：对音频文件进行预处理，提高说话人分离效果
  - 运行：`python3 scripts/audio_enhance.py input.wav output.wav`

## 使用说明

1. 确保在项目根目录下运行脚本
2. 确保MinIO服务正在运行
3. 确保已安装所有依赖包

## 注意事项

- 公开访问设置是永久性的，请谨慎使用
- 建议定期检查存储桶权限设置
- 生产环境中建议使用更严格的访问控制
