#!/bin/bash
set -e

# 获取脚本所在目录（项目根目录）
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 定义 Node.js 版本
NODE_VERSION="v20.11.1"
NODE_DIST="node-$NODE_VERSION-linux-x64"
NODE_URL="https://nodejs.org/dist/$NODE_VERSION/$NODE_DIST.tar.xz"
INSTALL_DIR="$HOME/.local_node"

# 创建安装目录
mkdir -p "$INSTALL_DIR"

# 下载并解压 Node.js
if [ ! -d "$INSTALL_DIR/$NODE_DIST" ]; then
    echo "📥 正在下载 Node.js $NODE_VERSION..."
    curl -L "$NODE_URL" | tar -xJ -C "$INSTALL_DIR"
    echo "✅ Node.js 下载完成"
fi

# 设置环境变量
export PATH="$INSTALL_DIR/$NODE_DIST/bin:$PATH"

echo "🚀 Node.js 环境已就绪"
node -v
npm -v

# 进入前端目录并安装依赖
cd "$SCRIPT_DIR/frontend"
echo "📦 正在安装依赖..."
npm install

echo "✨ 依赖安装完成，正在启动开发服务器..."
echo "📍 访问地址: http://localhost:5173"
npm run dev

