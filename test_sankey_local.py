#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
import pandas as pd
from pyecharts.charts import Sankey
from pyecharts import options as opts
import logging
from datetime import datetime
import hashlib
import threading
import signal
import requests
import urllib.parse

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 从原脚本导入SankeyService类
from sankey_service_with_polling import SankeyService

class LocalSankeyService(SankeyService):
    """本地测试版本的桑基图服务"""
    
    def __init__(self, 
                 watch_dir=None,
                 output_dir=None,
                 poll_interval=2,
                 log_file=None):
        
        # 设置本地测试路径
        if watch_dir is None:
            watch_dir = "/Users/tianzeyuan/Desktop/桑基图测试/excel"
        if output_dir is None:
            output_dir = "/Users/tianzeyuan/Desktop/桑基图测试/sankey"
        if log_file is None:
            log_file = "/Users/tianzeyuan/Desktop/桑基图测试/sankey_service.log"
        
        # 创建测试目录
        os.makedirs(watch_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        
        # 调用父类初始化
        super().__init__(watch_dir, output_dir, poll_interval, log_file)
        
        print(f"✅ 本地测试服务初始化完成")
        print(f"📁 监控目录: {watch_dir}")
        print(f"📁 输出目录: {output_dir}")
        print(f"📝 日志文件: {log_file}")
    
    def send_feishu_notification(self, html_file_path, budget_file_name):
        """本地测试版本 - 模拟发送飞书通知"""
        print(f"📱 模拟飞书通知:")
        print(f"   文件名: {budget_file_name}")
        print(f"   链接: http://localhost:8000/sankey/{os.path.basename(html_file_path)}")
        print(f"   (实际环境中会发送到飞书群聊)")

def main():
    """主函数"""
    print("🚀 启动桑基图服务本地测试...")
    
    # 创建本地测试目录
    test_base_dir = "/Users/tianzeyuan/Desktop/桑基图测试"
    excel_dir = os.path.join(test_base_dir, "excel")
    sankey_dir = os.path.join(test_base_dir, "sankey")
    log_file = os.path.join(test_base_dir, "sankey_service.log")
    
    print(f"📂 测试目录: {test_base_dir}")
    
    # 创建服务实例
    service = LocalSankeyService(
        watch_dir=excel_dir,
        output_dir=sankey_dir,
        poll_interval=2,
        log_file=log_file
    )
    
    print("\n" + "="*60)
    print("🎯 测试说明:")
    print("1. 将Excel文件放入: /Users/tianzeyuan/Desktop/桑基图测试/excel/")
    print("2. 生成的桑基图将保存到: /Users/tianzeyuan/Desktop/桑基图测试/sankey/")
    print("3. 按 Ctrl+C 停止服务")
    print("="*60 + "\n")
    
    try:
        # 启动服务
        service.run()
    except KeyboardInterrupt:
        print("\n🛑 服务已停止")
        service.stop()

if __name__ == "__main__":
    main()
