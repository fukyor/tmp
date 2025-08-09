# -*- coding: utf-8 -*-
# http使用代理教程 - 优化版本
import requests
import json
import time
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_proxy_ip():
    """
    获取代理IP的函数
    """
    # 请求地址
    url = "https://sch.shanchendaili.com/api.html?action=get_ip&key=HUc7f738a18983115379J5S9&time=5&count=10&type=json&province=215&city=215&only=1"
    
    try:
        # 发送GET请求，设置超时时间
        print("正在请求API接口...")
        rep = requests.get(url, timeout=10)
        
        # 检查状态码
        print(f"HTTP状态码: {rep.status_code}")
        
        if rep.status_code == 200:
            # 设置编码
            rep.encoding = 'utf-8'
            
            print("API响应原始内容:")
            print(rep.text)
            
            # 尝试解析JSON
            try:
                json_data = rep.json()
                print("\n解析后的JSON数据:")
                print(json.dumps(json_data, indent=2, ensure_ascii=False))
                
                # 如果有list字段，打印代理IP信息
                if 'list' in json_data:
                    print("\n获取到的代理IP列表:")
                    for i, proxy in enumerate(json_data['list'], 1):
                        print(f"{i}. IP: {proxy.get('sever', 'N/A')}:{proxy.get('port', 'N/A')}")
                        
                return json_data
                
            except json.JSONDecodeError:
                print("响应内容不是有效的JSON格式")
                return rep.text
                
        else:
            print(f"请求失败，状态码: {rep.status_code}")
            print(f"错误信息: {rep.text}")
            return None
            
    except requests.exceptions.Timeout:
        print("请求超时，请检查网络连接")
        return None
    except requests.exceptions.ConnectionError:
        print("连接错误，请检查网络连接")
        return None
    except requests.exceptions.RequestException as e:
        print(f"请求异常: {e}")
        return None

def test_single_proxy(proxy_info):
    """
    测试单个代理IP的有效性
    """
    sever = proxy_info.get('sever')
    port = proxy_info.get('port')
    
    if not sever or not port:
        return None, "缺少IP或端口信息"
    
    proxy_url = f"http://{sever}:{port}"
    test_url = "https://www.coze.cn/"
    
    proxies = {
        'http': proxy_url,
        'https': proxy_url
    }
    
    try:
        print(f"🔍 测试代理: {proxy_url}")
        
        # 使用代理请求coze.cn，设置较短的超时时间
        response = requests.get(
            test_url, 
            proxies=proxies, 
            timeout=15,  # 15秒超时
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        if response.status_code == 200:
            print(f"✅ 代理 {proxy_url} 有效 (状态码: {response.status_code})")
            return proxy_info, "成功"
        else:
            print(f"❌ 代理 {proxy_url} 无效 (状态码: {response.status_code})")
            return None, f"HTTP状态码: {response.status_code}"
            
    except requests.exceptions.ProxyError:
        print(f"❌ 代理 {proxy_url} 连接失败 (代理错误)")
        return None, "代理连接错误"
    except requests.exceptions.Timeout:
        print(f"❌ 代理 {proxy_url} 超时")
        return None, "请求超时"
    except requests.exceptions.ConnectionError:
        print(f"❌ 代理 {proxy_url} 连接错误")
        return None, "网络连接错误"
    except Exception as e:
        print(f"❌ 代理 {proxy_url} 测试异常: {e}")
        return None, f"异常: {str(e)}"

def test_proxy_list(json_data):
    """
    并发测试所有代理IP的有效性
    """
    if not isinstance(json_data, dict) or 'list' not in json_data:
        print("❌ 没有找到代理IP数据")
        return []
    
    proxy_list = json_data['list']
    valid_proxies = []
    
    print(f"\n🚀 开始测试 {len(proxy_list)} 个代理IP...")
    print("=" * 50)
    
    # 使用线程池并发测试，但限制并发数量避免过多请求
    with ThreadPoolExecutor(max_workers=3) as executor:
        # 提交所有测试任务
        future_to_proxy = {
            executor.submit(test_single_proxy, proxy): proxy 
            for proxy in proxy_list
        }
        
        # 收集结果
        for future in as_completed(future_to_proxy):
            try:
                proxy_info, status = future.result()
                if proxy_info:  # 如果代理有效
                    valid_proxies.append(proxy_info)
            except Exception as e:
                print(f"测试过程中出现异常: {e}")
    
    print("=" * 50)
    print(f"✅ 测试完成！有效代理: {len(valid_proxies)}/{len(proxy_list)}")
    
    return valid_proxies

def format_proxy_list(proxy_list):
    """
    将有效的代理IP数据格式化为"http://ip:port"格式
    """
    formatted_proxies = []
    
    for proxy in proxy_list:
        sever = proxy.get('sever')
        port = proxy.get('port')
        
        if sever and port:
            formatted_proxy = f'"http://{sever}:{port}"'
            formatted_proxies.append(formatted_proxy)
    
    return formatted_proxies

def save_to_file(proxy_list, filename="ip.txt"):
    """
    将格式化的代理列表保存到文件
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("PROXY_POOL = [\n")
            for i, proxy in enumerate(proxy_list):
                if i == len(proxy_list) - 1:  # 最后一行不加逗号
                    f.write(f"    {proxy}\n")
                else:
                    f.write(f"    {proxy},\n")
            f.write("]\n")
        
        print(f"\n✅ 有效代理IP列表已成功保存到 {filename}")
        print(f"共保存了 {len(proxy_list)} 个有效代理IP")
        
        # 显示保存的内容
        print(f"\n📄 {filename} 文件内容:")
        with open(filename, 'r', encoding='utf-8') as f:
            print(f.read())
            
    except Exception as e:
        print(f"❌ 保存文件时出错: {e}")

def main():
    """
    主函数
    """
    print("=== 代理IP获取与测试工具 ===")
    
    # 获取代理IP数据
    result = get_proxy_ip()
    
    if result:
        print("\n🔄 开始测试代理有效性...")
        
        # 测试代理有效性
        valid_proxies = test_proxy_list(result)
        
        if valid_proxies:
            print(f"\n🎉 找到 {len(valid_proxies)} 个有效代理！")
            
            # 格式化有效代理列表
            formatted_proxies = format_proxy_list(valid_proxies)
            
            print("有效代理列表:")
            for proxy in formatted_proxies:
                print(f"  {proxy}")
            
            # 保存到文件
            save_to_file(formatted_proxies)
            
        else:
            print("\n😔 很遗憾，没有找到有效的代理IP")
            print("建议:")
            print("- 检查网络连接")
            print("- 尝试更换代理服务商")
            print("- 稍后再试")
            
    else:
        print("\n❌ 获取代理IP失败!")

if __name__ == "__main__":
    main()