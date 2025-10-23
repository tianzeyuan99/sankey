#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import os

def analyze_excel_file():
    """分析Excel文件内容"""
    file_path = "/Users/tianzeyuan/Desktop/预算桑基图数据/应用平台室项目预算2_副本.xlsx"
    
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return
    
    print(f"📄 分析文件: {file_path}")
    print("="*80)
    
    try:
        # 读取Excel文件
        excel_file = pd.ExcelFile(file_path)
        
        print(f"📋 工作表列表: {excel_file.sheet_names}")
        print()
        
        # 分析每个工作表
        for sheet_name in excel_file.sheet_names:
            print(f"📊 工作表: {sheet_name}")
            print("-" * 60)
            
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            print(f"行数: {len(df)}")
            print(f"列数: {len(df.columns)}")
            print(f"列名: {list(df.columns)}")
            print()
            
            # 显示前几行数据
            print("前5行数据:")
            print(df.head().to_string())
            print()
            
            # 分析数据内容
            print("数据统计:")
            for col in df.columns:
                if df[col].dtype == 'object':  # 文本列
                    unique_values = df[col].dropna().unique()
                    print(f"  {col}: {len(unique_values)} 个唯一值")
                    if len(unique_values) <= 20:  # 如果唯一值不多，显示出来
                        print(f"    值: {list(unique_values)}")
                    else:
                        print(f"    前10个值: {list(unique_values[:10])}")
                else:  # 数值列
                    print(f"  {col}: 数值列, 范围 {df[col].min()} - {df[col].max()}")
            print()
            
    except Exception as e:
        print(f"❌ 读取文件失败: {e}")

if __name__ == "__main__":
    analyze_excel_file()
