#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import subprocess
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading
import time

class LocalHTTPHandler(SimpleHTTPRequestHandler):
    """本地HTTP服务器处理器"""
    
    def __init__(self, *args, **kwargs):
        # 设置服务器根目录
        self.directory = "/Users/tianzeyuan/Desktop/桑基图测试"
        super().__init__(*args, directory=self.directory, **kwargs)
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[HTTP] {format % args}")

def start_http_server():
    """启动本地HTTP服务器"""
    port = 8000
    directory = "/Users/tianzeyuan/Desktop/桑基图测试"
    
    # 确保目录存在
    os.makedirs(directory, exist_ok=True)
    
    print(f"🌐 启动本地HTTP服务器...")
    print(f"📁 服务目录: {directory}")
    print(f"🔗 访问地址: http://localhost:{port}")
    print(f"📊 桑基图访问: http://localhost:{port}/sankey/")
    print("按 Ctrl+C 停止服务器\n")
    
    try:
        # 创建HTTP服务器
        server = HTTPServer(('localhost', port), LocalHTTPHandler)
        
        # 启动服务器
        server.serve_forever()
        
    except KeyboardInterrupt:
        print("\n🛑 HTTP服务器已停止")
        server.shutdown()
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ 端口 {port} 已被占用，请尝试其他端口或停止占用该端口的程序")
        else:
            print(f"❌ 启动HTTP服务器失败: {e}")

if __name__ == "__main__":
    start_http_server()
