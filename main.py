#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stock-agent-v3 主入口文件"""
import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def main():
    """主函数"""
    print("🚀 stock-agent-v3 启动中...")
    print("📁 请使用以下命令启动服务：")
    print()
    print("🔧 启动API服务:")
    print("   cd docker && docker compose up api -d")
    print()
    print("📊 启动监控服务:")
    print("   cd docker && docker compose up poller -d")
    print()
    print("⚙️  启动工作进程:")
    print("   cd docker && docker compose up worker -d")
    print()
    print("📋 查看所有服务:")
    print("   cd docker && docker compose up -d")
    print()
    print("📝 查看日志:")
    print("   cd docker && docker compose logs -f")

if __name__ == "__main__":
    main()
