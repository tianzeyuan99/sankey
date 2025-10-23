#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
import os

def test_feishu_notification():
    """测试飞书通知功能"""
    webhook_url = "https://open.w.cnooc.com.cn/open-apis/bot/v2/hook/202fae17-fef6-46d2-b094-123bb3920684"
    
    # 模拟桑基图生成完成的通知
    html_file_path = "/home/cnooc/file/sankey/应用平台室项目预算_桑基图.html"
    budget_file_name = "应用平台室项目预算"
    
    message = {
        "msg_type": "text",
        "content": {
            "text": "📊 桑基图生成完成！\n\n文件名：{}\n访问链接：http://10.77.79.147:8000/sankey/{}".format(
                budget_file_name, os.path.basename(html_file_path)
            )
        }
    }
    
    try:
        print("正在发送桑基图完成通知...")
        response = requests.post(webhook_url, json=message, timeout=10)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 0:
                print("✅ 飞书通知发送成功！")
                print("📱 请在飞书群聊中查看消息")
            else:
                print(f"❌ 发送失败: {result.get('msg', '未知错误')}")
        else:
            print(f"❌ HTTP请求失败: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求出错: {e}")
    except Exception as e:
        print(f"❌ 其他错误: {e}")

if __name__ == "__main__":
    test_feishu_notification()
