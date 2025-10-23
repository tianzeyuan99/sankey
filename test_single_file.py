#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from test_sankey_local import LocalSankeyService

def test_single_file():
    """测试单个文件处理"""
    print("🧪 单次文件处理测试")
    
    # 设置测试目录
    test_base_dir = "/Users/tianzeyuan/Desktop/桑基图测试"
    excel_dir = os.path.join(test_base_dir, "excel")
    sankey_dir = os.path.join(test_base_dir, "sankey")
    log_file = os.path.join(test_base_dir, "sankey_service.log")
    
    # 创建服务实例
    service = LocalSankeyService(
        watch_dir=excel_dir,
        output_dir=sankey_dir,
        poll_interval=2,
        log_file=log_file
    )
    
    # 测试文件路径
    test_file = "/Users/tianzeyuan/Desktop/预算桑基图数据/应用平台室项目预算1.xlsx"
    
    if os.path.exists(test_file):
        print(f"📄 测试文件: {test_file}")
        
        # 复制测试文件到监控目录
        import shutil
        dest_file = os.path.join(excel_dir, os.path.basename(test_file))
        shutil.copy2(test_file, dest_file)
        print(f"📋 文件已复制到: {dest_file}")
        
        # 执行单次处理
        print("🔄 开始处理...")
        service.process_directory_once()
        print("✅ 处理完成！")
        
        # 显示生成的文件
        if os.path.exists(sankey_dir):
            files = os.listdir(sankey_dir)
            if files:
                print(f"📊 生成的桑基图文件:")
                for file in files:
                    print(f"   - {file}")
            else:
                print("❌ 未生成桑基图文件")
    else:
        print(f"❌ 测试文件不存在: {test_file}")
        print("请确保文件路径正确")

if __name__ == "__main__":
    test_single_file()
