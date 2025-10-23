#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import urllib.parse

def test_url_encoding():
    """测试URL编码效果"""
    # 测试文件名
    filename = "应用平台室项目预算1_桑基图.html"
    
    # 原始URL
    original_url = f"http://10.77.79.147:8000/sankey/{filename}"
    
    # 编码后的URL
    encoded_filename = urllib.parse.quote(filename)
    encoded_url = f"http://10.77.79.147:8000/sankey/{encoded_filename}"
    
    print("原始文件名:", filename)
    print("编码后文件名:", encoded_filename)
    print()
    print("原始URL:", original_url)
    print("编码后URL:", encoded_url)
    print()
    print("编码后的URL应该可以在飞书中直接点击！")

if __name__ == "__main__":
    test_url_encoding()
