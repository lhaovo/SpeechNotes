#!/bin/bash

# Docker入口脚本

set -e

echo "🚀 voice_3d 服务启动中..."

# 等待GPU可用（如果使用GPU）
if command -v nvidia-smi &> /dev/null; then
    echo "🔍 检查GPU状态..."
    nvidia-smi
    echo "✅ GPU检查完成"
fi

# 检查环境变量
echo "🔧 环境配置:"
echo "   ASR_API_URL: ${ASR_API_URL:-'未设置'}"
echo "   ASR_MODEL: ${ASR_MODEL:-'FunAudioLLM/SenseVoiceSmall'}"
if [ -n "${ASR_API_KEY}" ]; then
    echo "   ASR_API_KEY: 已配置"
else
    echo "   ASR_API_KEY: 未设置（请设置ASR_API_KEY环境变量）"
fi
echo "   ENABLE_OVERLAP: ${ENABLE_OVERLAP:-'false'}"
echo "   HF_ACCESS_TOKEN: ${HF_ACCESS_TOKEN:-'未设置'}"

# 创建必要的目录
mkdir -p /app/logs /app/temp /app/models

# 设置日志文件
LOG_FILE="/app/logs/voice_3d.log"

# 启动服务
echo "🚀 启动FastAPI服务..."
exec python3 run.py 