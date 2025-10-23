#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json

def test_feishu_bot():
    """测试飞书机器人Webhook"""
    webhook_url = "https://open.w.cnooc.com.cn/open-apis/bot/v2/hook/202fae17-fef6-46d2-b094-123bb3920684"
    
    # 测试消息
    message = {
        "msg_type": "text",
        "content": {
            "text": "🧪 飞书机器人测试消息\n\n这是一条测试消息，用于验证机器人是否正常工作。"
        }
    }
    
    try:
        print("正在发送测试消息...")
        response = requests.post(webhook_url, json=message, timeout=10)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 0:
                print("✅ 测试成功！消息已发送到飞书群聊")
            else:
                print(f"❌ 发送失败: {result.get('msg', '未知错误')}")
        else:
            print(f"❌ HTTP请求失败: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求出错: {e}")
    except Exception as e:
        print(f"❌ 其他错误: {e}")

if __name__ == "__main__":
    test_feishu_bot()
