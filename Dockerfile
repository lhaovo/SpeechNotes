# 使用NVIDIA CUDA 11.8作为基础镜像
FROM nvidia/cuda:11.8.0-devel-ubuntu22.04

# 设置环境变量
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-dev \
    ffmpeg \
    libsndfile1 \
    libportaudio2 \
    portaudio19-dev \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 创建python3软链接
RUN ln -s /usr/bin/python3 /usr/bin/python

# 升级pip
RUN python -m pip install --upgrade pip

COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir speakerlab
# RUN pip install torch==2.1.1+cu118 torchvision==0.16.1+cu118 torchaudio==2.1.1+cu118 \
#     -f https://download.pytorch.org/whl/torch_stable.html
RUN pip install --no-cache-dir pyannote.audio

RUN pip install --force-reinstall --no-deps numpy==1.23.5
# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p /app/logs /app/temp /app/models

# 设置权限
RUN chmod +x start.sh docker-entrypoint.sh

# 暴露端口
EXPOSE 8379

# 设置健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8379/health || exit 1

# 设置入口点
ENTRYPOINT ["/app/docker-entrypoint.sh"] 