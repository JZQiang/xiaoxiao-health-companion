#!/bin/bash
# 设置工作目录为 ai-companion
cd /Users/kuailiangjia-it_1/ai-companion

# 确保 Python 路径可用
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# 启动
exec python3 health_companion.py
