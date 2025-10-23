#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import threading
import time
import signal

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from test_sankey_local import LocalSankeyService
from start_local_http_server import start_http_server

def run_local_test():
    """运行本地测试环境"""
    print("🚀 启动桑基图本地测试环境")
    print("="*60)
    
    # 创建测试目录
    test_base_dir = "/Users/tianzeyuan/Desktop/桑基图测试"
    excel_dir = os.path.join(test_base_dir, "excel")
    sankey_dir = os.path.join(test_base_dir, "sankey")
    
    os.makedirs(excel_dir, exist_ok=True)
    os.makedirs(sankey_dir, exist_ok=True)
    
    print(f"📂 测试目录: {test_base_dir}")
    print(f"📁 Excel监控目录: {excel_dir}")
    print(f"📁 桑基图输出目录: {sankey_dir}")
    
    # 创建桑基图服务实例
    service = LocalSankeyService(
        watch_dir=excel_dir,
        output_dir=sankey_dir,
        poll_interval=2,
        log_file=os.path.join(test_base_dir, "sankey_service.log")
    )
    
    # 启动HTTP服务器线程
    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()
    
    # 等待HTTP服务器启动
    time.sleep(2)
    
    print("\n" + "="*60)
    print("🎯 测试说明:")
    print("1. 将Excel文件放入监控目录进行自动处理")
    print("2. 生成的桑基图可通过浏览器访问")
    print("3. 按 Ctrl+C 停止所有服务")
    print("="*60 + "\n")
    
    try:
        # 启动桑基图服务（主线程）
        service.run()
    except KeyboardInterrupt:
        print("\n🛑 正在停止所有服务...")
        service.stop()
        print("✅ 所有服务已停止")

if __name__ == "__main__":
    run_local_test()
