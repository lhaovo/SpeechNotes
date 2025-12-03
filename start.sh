#!/bin/bash

# 说话人识别与语音转文字服务启动脚本

echo "🚀 启动说话人识别与语音转文字服务..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装Python3"
    exit 1
fi

# 检查依赖
if [ ! -f "requirements.txt" ]; then
    echo "❌ requirements.txt 文件不存在"
    exit 1
fi

# 安装依赖（如果需要）
echo "📦 检查并安装依赖..."
pip3 install -r requirements.txt

# 检查环境变量文件
if [ -f ".env" ]; then
    echo "📋 加载 .env 文件..."
    export $(cat .env | grep -v '^#' | xargs)
fi

# 设置默认值
export ASR_API_URL=${ASR_API_URL:-"https://api.siliconflow.cn/v1/audio/transcriptions"}
export ASR_API_KEY=${ASR_API_KEY:-""}
export ASR_MODEL=${ASR_MODEL:-"FunAudioLLM/SenseVoiceSmall"}
export ENABLE_OVERLAP=${ENABLE_OVERLAP:-"false"}
export HOST=${HOST:-"0.0.0.0"}
export PORT=${PORT:-"8379"}

# 显示配置信息
echo "🔧 服务配置:"
echo "   ASR API: $ASR_API_URL"
echo "   ASR模型: $ASR_MODEL"
if [ -n "$ASR_API_KEY" ]; then
    echo "   ASR API Key: 已配置"
else
    echo "   ASR API Key: 未配置（请设置ASR_API_KEY环境变量）"
fi
echo "   启用重叠检测: $ENABLE_OVERLAP"
echo "   服务地址: $HOST:$PORT"

# 检查重叠检测配置
if [ "$ENABLE_OVERLAP" = "true" ] && [ -z "$HF_ACCESS_TOKEN" ]; then
    echo "⚠️  警告: 启用了重叠检测但未设置HF_ACCESS_TOKEN"
    echo "   重叠检测功能可能无法正常工作"
fi

# 启动服务
echo "🚀 启动服务..."
echo "服务地址: http://$HOST:$PORT"
echo "API文档: http://$HOST:$PORT/docs"
echo "健康检查: http://$HOST:$PORT/health"
echo "按 Ctrl+C 停止服务"

# 使用重构后的代码结构启动
python3 run.py 