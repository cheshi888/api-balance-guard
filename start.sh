#!/bin/bash
# API余额监控守护进程启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 创建必要目录
mkdir -p backup logs

# 设置环境变量（如果需要）
# export TELEGRAM_BOT_TOKEN="your_bot_token"
# export TELEGRAM_CHAT_ID="your_chat_id"

echo "=========================================="
echo "API余额监控守护进程"
echo "=========================================="
echo "启动时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "工作目录: $(pwd)"
echo ""

# 运行测试
echo "运行测试..."
python3 test_guard.py

if [ $? -eq 0 ]; then
    echo ""
    echo "测试通过，启动守护进程..."
    echo "按 Ctrl+C 停止"
    echo ""

    # 启动守护进程
    python3 -m core.guardian
else
    echo ""
    echo "测试失败，请检查错误"
    exit 1
fi
