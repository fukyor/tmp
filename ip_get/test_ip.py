# -*- coding: utf-8 -*-
# 代理IP有效性检测工具
import requests
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

def read_proxy_file(filename="ip.txt"):
    """
    读取代理IP文件
    """
    if not os.path.exists(filename):
        print(f"❌ 文件 {filename} 不存在")
        return []
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式提取代理IP
        # 匹配格式："http://ip:port"
        proxy_pattern = r'"(http://[^"]+)"'
        proxies = re.findall(proxy_pattern, content)
        
        print(f"📄 从 {filename} 读取到 {len(proxies)} 个代理IP")
        
        if proxies:
            print("代理列表:")
            for i, proxy in enumerate(proxies, 1):
                print(f"  {i}. {proxy}")
        
        return proxies
        
    except Exception as e:
        print(f"❌ 读取文件时出错: {e}")
        return []

def test_single_proxy(proxy_url, index, total):
    """
    测试单个代理IP的有效性
    """
    test_url = "https://www.coze.cn/"
    
    proxies = {
        'http': proxy_url,
        'https': proxy_url
    }
    
    try:
        print(f"🔍 [{index}/{total}] 测试代理: {proxy_url}")
        
        start_time = time.time()
        
        # 使用代理请求coze.cn
        response = requests.get(
            test_url, 
            proxies=proxies, 
            timeout=15,  # 15秒超时
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        response_time = round(time.time() - start_time, 2)
        
        if response.status_code == 200:
            print(f"✅ [{index}/{total}] 代理 {proxy_url} 有效 (状态码: {response.status_code}, 响应时间: {response_time}s)")
            return proxy_url, True, response_time, response.status_code
        else:
            print(f"❌ [{index}/{total}] 代理 {proxy_url} 无效 (状态码: {response.status_code}, 响应时间: {response_time}s)")
            return proxy_url, False, response_time, response.status_code
            
    except requests.exceptions.ProxyError:
        print(f"❌ [{index}/{total}] 代理 {proxy_url} 连接失败 (代理错误)")
        return proxy_url, False, 0, "代理错误"
    except requests.exceptions.Timeout:
        print(f"❌ [{index}/{total}] 代理 {proxy_url} 超时")
        return proxy_url, False, 0, "超时"
    except requests.exceptions.ConnectionError:
        print(f"❌ [{index}/{total}] 代理 {proxy_url} 连接错误")
        return proxy_url, False, 0, "连接错误"
    except Exception as e:
        print(f"❌ [{index}/{total}] 代理 {proxy_url} 测试异常: {e}")
        return proxy_url, False, 0, f"异常: {str(e)}"

def test_proxy_list(proxy_list):
    """
    并发测试所有代理IP的有效性
    """
    if not proxy_list:
        print("❌ 没有代理IP需要测试")
        return [], []
    
    valid_proxies = []
    invalid_proxies = []
    
    print(f"\n🚀 开始测试 {len(proxy_list)} 个代理IP...")
    print("=" * 70)
    
    # 使用线程池并发测试，限制并发数量
    with ThreadPoolExecutor(max_workers=3) as executor:
        # 提交所有测试任务
        future_to_proxy = {
            executor.submit(test_single_proxy, proxy, i+1, len(proxy_list)): proxy 
            for i, proxy in enumerate(proxy_list)
        }
        
        # 收集结果
        for future in as_completed(future_to_proxy):
            try:
                proxy_url, is_valid, response_time, status = future.result()
                
                if is_valid:
                    valid_proxies.append({
                        'url': proxy_url,
                        'response_time': response_time,
                        'status': status
                    })
                else:
                    invalid_proxies.append({
                        'url': proxy_url,
                        'error': status
                    })
                    
            except Exception as e:
                print(f"测试过程中出现异常: {e}")
    
    print("=" * 70)
    print(f"✅ 测试完成！")
    print(f"📊 结果统计:")
    print(f"   - 有效代理: {len(valid_proxies)}")
    print(f"   - 无效代理: {len(invalid_proxies)}")
    print(f"   - 有效率: {len(valid_proxies)/len(proxy_list)*100:.1f}%")
    
    return valid_proxies, invalid_proxies

def display_results(valid_proxies, invalid_proxies):
    """
    显示详细测试结果
    """
    if valid_proxies:
        print(f"\n🎉 有效代理列表 ({len(valid_proxies)}个):")
        print("-" * 50)
        for i, proxy in enumerate(valid_proxies, 1):
            print(f"{i:2d}. {proxy['url']} (响应时间: {proxy['response_time']}s)")
    
    if invalid_proxies:
        print(f"\n💔 无效代理列表 ({len(invalid_proxies)}个):")
        print("-" * 50)
        for i, proxy in enumerate(invalid_proxies, 1):
            print(f"{i:2d}. {proxy['url']} (原因: {proxy['error']})")

def save_valid_proxies(valid_proxies, filename="valid_ip.txt"):
    """
    保存有效的代理IP到新文件
    """
    if not valid_proxies:
        print("😔 没有有效的代理IP需要保存")
        return
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# 有效代理IP列表\n")
            f.write(f"# 测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 共 {len(valid_proxies)} 个有效代理\n\n")
            
            f.write("VALID_PROXY_POOL = [\n")
            for i, proxy in enumerate(valid_proxies):
                proxy_url = proxy['url']
                response_time = proxy['response_time']
                
                if i == len(valid_proxies) - 1:  # 最后一行不加逗号
                    f.write(f'    "{proxy_url}"  \n')
                else:
                    f.write(f'    "{proxy_url}" \n')
            f.write("]\n")
        
        print(f"\n✅ 有效代理已保存到 {filename}")
        
    except Exception as e:
        print(f"❌ 保存文件时出错: {e}")

def main():
    """
    主函数
    """
    print("=== 代理IP有效性检测工具 ===")
    print("目标网站: https://www.coze.cn/")
    print()
    
    # 读取代理文件
    proxy_list = read_proxy_file("ip.txt")
    
    if not proxy_list:
        return
    
    # 测试代理有效性
    valid_proxies, invalid_proxies = test_proxy_list(proxy_list)
    
    # 显示详细结果
    display_results(valid_proxies, invalid_proxies)
    
    # 询问是否保存有效代理
    if valid_proxies:
        print(f"\n💾 是否将 {len(valid_proxies)} 个有效代理保存到 valid_ip.txt ?")
        choice = input("请输入 y/yes 保存，其他键跳过: ").lower().strip()
        
        if choice in ['y', 'yes']:
            save_valid_proxies(valid_proxies)
        else:
            print("已跳过保存")
    
    print("\n🎯 检测完成！")

if __name__ == "__main__":
    main()
