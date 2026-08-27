#!/bin/bash
# 健康养生顾问 - 启动脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================="
echo "  🌿 健康养生顾问 App"
echo "========================================="

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 python3，请先安装 Python 3.8+"
    exit 1
fi

# 检查依赖
echo "📦 检查依赖..."
python3 -c "import fastapi, uvicorn, pydantic, sqlalchemy, qrcode, jwt" 2>/dev/null || {
    echo "📦 安装依赖..."
    pip3 install -r requirements.txt
}

# 检查语料库
if [ ! -f "corpus/diseases.json" ]; then
    echo "📚 生成语料库..."
    python3 generate_corpus.py
fi

# 初始化数据库和种子数据
if [ ! -f "health_advisor.db" ]; then
    echo "🗄️ 初始化数据库..."
    python3 seed_data.py
fi

echo ""
echo "✅ 准备就绪"
echo "🌐 访问地址: http://127.0.0.1:8765"
echo "📖 API文档:   http://127.0.0.1:8765/docs"
echo "🚪 按 Ctrl+C 停止服务"
echo ""

python3 -m uvicorn src.app:app --host 127.0.0.1 --port 8765
