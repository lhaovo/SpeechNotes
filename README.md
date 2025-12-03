# SpeechNotes - 语音转文字与分析服务

一个集成说话人分离、语音识别和AI分析的全栈应用。

## 核心功能

- **说话人分离**：基于cam++的多说话人识别和分离
- **语音转文字**：集成硅基流动ASR服务（SenseVoice/TeleSpeechASR）
- **AI分析**：对话内容智能分析和总结（DeepSeek）
- **音频存储**：可选的MinIO对象存储支持
- **现代前端**：基于React的响应式Web界面

## 快速开始

### 后端服务

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
./start.sh
# 或
python3 run.py
```

后端服务将在 http://localhost:8379 启动，API文档访问 http://localhost:8379/docs

### 前端服务

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 http://localhost:5173 启动

### 一键启动

```bash
# 启动后端
./start.sh &

# 启动前端
./start_frontend.sh
```

## Docker 部署

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

## 环境配置

关键环境变量（可通过 .env 文件配置）：

```bash
# ASR服务
ASR_API_URL=https://api.siliconflow.cn/v1/audio/transcriptions
ASR_API_KEY=your_api_key
ASR_MODEL=TeleAI/TeleSpeechASR

# AI分析
AI_ANALYSIS_BASE_URL=https://api.deepseek.com/v1
AI_ANALYSIS_API_KEY=your_api_key

# 存储（可选）
ENABLE_AUDIO_STORAGE=false
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=root
MINIO_SECRET_KEY=password

# 服务端口
PORT=8379
```

## 系统要求

- Python 3.8+
- Node.js 16+
- FFmpeg（音频格式转换）
- CUDA（可选，GPU加速）

## 技术栈

**后端**：FastAPI + PyTorch + 3D-Speaker  
**前端**：React + Vite + TailwindCSS  
**存储**：MinIO（可选）  
**部署**：Docker + Docker Compose

## 项目结构

```
SpeechNotes/
├── app/                # 后端应用
│   ├── api/           # API路由
│   ├── core/          # 核心配置
│   ├── services/      # 业务服务
│   └── models/        # 数据模型
├── frontend/          # 前端应用
│   └── src/
│       ├── components/ # React组件
│       └── lib/       # 工具库
├── requirements.txt   # Python依赖
├── run.py            # 后端入口
└── docker-compose.yml # Docker配置
```