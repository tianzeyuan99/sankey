#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_basic_functionality():
    """基础功能测试"""
    print("🧪 基础功能测试")
    
    # 创建测试目录
    test_base_dir = "/Users/tianzeyuan/Desktop/桑基图测试"
    excel_dir = os.path.join(test_base_dir, "excel")
    sankey_dir = os.path.join(test_base_dir, "sankey")
    log_file = os.path.join(test_base_dir, "sankey_service.log")
    
    print(f"📂 测试目录: {test_base_dir}")
    print(f"📁 Excel目录: {excel_dir}")
    print(f"📁 桑基图目录: {sankey_dir}")
    print(f"📝 日志文件: {log_file}")
    
    # 创建目录
    os.makedirs(excel_dir, exist_ok=True)
    os.makedirs(sankey_dir, exist_ok=True)
    
    # 测试文件路径
    test_file = "/Users/tianzeyuan/Desktop/预算桑基图数据/应用平台室项目预算2_副本.xlsx"
    
    if os.path.exists(test_file):
        print(f"📄 找到测试文件: {test_file}")
        
        # 复制文件到测试目录
        import shutil
        dest_file = os.path.join(excel_dir, "test_budget.xlsx")
        shutil.copy2(test_file, dest_file)
        print(f"📋 文件已复制到: {dest_file}")
        
        # 测试导入
        try:
            from sankey_service_with_polling import SankeyService
            print("✅ 成功导入SankeyService")
            
            # 创建服务实例
            service = SankeyService(
                watch_dir=excel_dir,
                output_dir=sankey_dir,
                poll_interval=2,
                log_file=log_file
            )
            print("✅ 成功创建服务实例")
            
            # 执行单次处理
            print("🔄 开始处理文件...")
            service.process_directory_once()
            print("✅ 文件处理完成")
            
            # 检查生成的文件
            if os.path.exists(sankey_dir):
                files = os.listdir(sankey_dir)
                if files:
                    print(f"📊 生成的桑基图文件:")
                    for file in files:
                        print(f"   - {file}")
                else:
                    print("❌ 未生成桑基图文件")
            
        except Exception as e:
            print(f"❌ 测试失败: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"❌ 测试文件不存在: {test_file}")

if __name__ == "__main__":
    test_basic_functionality()
