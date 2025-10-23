#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import threading
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sankey_service_with_polling import SankeyService

class LocalHTTPHandler(SimpleHTTPRequestHandler):
    """本地HTTP服务器处理器"""
    
    def __init__(self, *args, **kwargs):
        self.directory = "/Users/tianzeyuan/Desktop/桑基图测试"
        super().__init__(*args, directory=self.directory, **kwargs)
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[HTTP] {format % args}")

def start_http_server():
    """启动HTTP服务器"""
    port = 8000
    directory = "/Users/tianzeyuan/Desktop/桑基图测试"
    
    print(f"🌐 启动HTTP服务器...")
    print(f"📁 服务目录: {directory}")
    print(f"🔗 访问地址: http://localhost:{port}")
    
    try:
        server = HTTPServer(('localhost', port), LocalHTTPHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 HTTP服务器已停止")
        server.shutdown()
    except Exception as e:
        print(f"❌ HTTP服务器错误: {e}")

def test_complete_workflow():
    """完整工作流测试"""
    print("🚀 桑基图服务完整测试")
    print("="*60)
    
    # 创建测试目录
    test_base_dir = "/Users/tianzeyuan/Desktop/桑基图测试"
    excel_dir = os.path.join(test_base_dir, "excel")
    sankey_dir = os.path.join(test_base_dir, "sankey")
    log_file = os.path.join(test_base_dir, "sankey_service.log")
    
    os.makedirs(excel_dir, exist_ok=True)
    os.makedirs(sankey_dir, exist_ok=True)
    
    print(f"📂 测试目录: {test_base_dir}")
    print(f"📁 Excel监控目录: {excel_dir}")
    print(f"📁 桑基图输出目录: {sankey_dir}")
    
    # 启动HTTP服务器线程
    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()
    
    # 等待HTTP服务器启动
    time.sleep(2)
    
    # 创建桑基图服务
    service = SankeyService(
        watch_dir=excel_dir,
        output_dir=sankey_dir,
        poll_interval=2,
        log_file=log_file
    )
    
    print("\n" + "="*60)
    print("🎯 测试说明:")
    print("1. 将Excel文件放入监控目录")
    print("2. 观察控制台输出")
    print("3. 通过浏览器访问生成的桑基图")
    print("4. 按 Ctrl+C 停止服务")
    print("="*60 + "\n")
    
    # 测试文件处理
    test_file = "/Users/tianzeyuan/Desktop/预算桑基图数据/应用平台室项目预算1.xlsx"
    if os.path.exists(test_file):
        import shutil
        dest_file = os.path.join(excel_dir, "test_budget.xlsx")
        shutil.copy2(test_file, dest_file)
        print(f"📄 测试文件已复制到: {dest_file}")
        
        # 执行单次处理
        service.process_directory_once()
        
        # 检查生成的文件
        if os.path.exists(sankey_dir):
            files = os.listdir(sankey_dir)
            if files:
                print(f"📊 生成的桑基图文件:")
                for file in files:
                    print(f"   - {file}")
                    print(f"   🔗 访问链接: http://localhost:8000/sankey/{file}")
    
    print("\n🎉 测试完成！")
    print("💡 提示：可以通过浏览器访问 http://localhost:8000/sankey/ 查看生成的桑基图")

if __name__ == "__main__":
    test_complete_workflow()
