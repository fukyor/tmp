# ========== 可配置参数 ==========
API_BASE_URL = "http://localhost:8000"
MODEL_NAME = "igiugo/campus"  # 使用实际服务端注册的模型名称
MAX_TOKENS = 100
TEMPERATURE = 0.7

import requests
import json

def test_models_list():
    """测试模型列表接口"""
    url = f"{API_BASE_URL}/v1/models"
    response = requests.get(url)
    print(f"模型列表: {response.status_code}")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    return response.status_code == 200

def test_chat_completion(message):
    """测试聊天补全接口（使用服务端系统提示词）"""
    url = f"{API_BASE_URL}/v1/chat/completions"
    payload = {
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": message}],
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE
    }
    
    headers = {'Content-Type': 'application/json'}
    response = requests.post(url, headers=headers, data=json.dumps(payload, ensure_ascii=False))
    
    print(f"聊天测试: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"用户: {message}")
        print(f"理小问: {result['choices'][0]['message']['content']}")
        print(f"Token用量: {result.get('usage', {})}")
    else:
        print(f"错误: {response.text}")
    
    return response.status_code == 200

def run_tests():
    """运行所有测试"""
    print("=== API测试开始 ===")
    
    # 测试模型列表
    if test_models_list():
        print("✓ 模型列表测试通过")
    else:
        print("✗ 模型列表测试失败")
        return
    
    print("\n" + "="*50 + "\n")
    
    # 测试聊天功能
    test_messages = ["hello", "重庆理工大学是一所什么学校", "介绍一下你自己"]
    
    for msg in test_messages:
        print(f"\n--- 测试消息: {msg} ---")
        if test_chat_completion(msg):
            print("✓ 测试通过")
        else:
            print("✗ 测试失败")
        print("-" * 30)
    
    print("\n=== API测试完成 ===")

if __name__ == "__main__":
    run_tests()
