"""
Coze API诊断脚本
用于检查API状态、Token有效性、Bot可用性等
"""

import asyncio
import json
import logging
import traceback
from typing import Optional

from cozepy import COZE_CN_BASE_URL, AsyncCoze, Coze, DeviceOAuthApp, Message, AsyncTokenAuth, TokenAuth, setup_logging

# 配置参数
COZE_API_BASE = "https://api.coze.cn"
COZE_API_TOKEN = "pat_8EV4sFKbr9swlAylJk8yGCrVrNUPXrXrGoIbDkgqQ3xdDHC2BI2jcJWmY4pyIFM6"
COZE_BOT_ID = "7510488907680186387"
WORKSPACE_ID = "7513113658986135578"

def get_coze_api_base() -> str:
    return COZE_API_BASE if COZE_API_BASE else COZE_CN_BASE_URL

def get_coze_api_token() -> str:
    return COZE_API_TOKEN

async def diagnose_async_client():
    """诊断异步客户端"""
    print("\n" + "="*50)
    print("诊断异步客户端")
    print("="*50)
    
    try:
        # 创建异步客户端
        coze = AsyncCoze(auth=AsyncTokenAuth(token=get_coze_api_token()), base_url=get_coze_api_base())
        print("✓ AsyncCoze 客户端创建成功")
        
        # 测试获取Bot列表
        print(f"正在获取工作空间 {WORKSPACE_ID} 的Bot列表...")
        try:
            bots_page = await coze.bots.list(space_id=WORKSPACE_ID, page_size=10)
            bot_count = 0
            async for bot in bots_page:
                print(f"  Bot: {bot.bot_id} - {bot.bot_name}")
                bot_count += 1
                if bot_count >= 5:  # 只显示前5个
                    break
            print(f"✓ 成功获取到 {bot_count} 个Bot")
        except Exception as e:
            print(f"✗ 获取Bot列表失败: {e}")
            traceback.print_exc()
        
        # 测试简单聊天
        print(f"\n测试与Bot {COZE_BOT_ID} 的聊天...")
        try:
            chat = await coze.chat.create(
                bot_id=COZE_BOT_ID,
                user_id="test_user_123",
                additional_messages=[
                    Message.build_user_question_text("你好，请简单回答一下测试"),
                ],
            )
            print(f"✓ 聊天创建成功，ID: {chat.id}")
            print(f"  状态: {chat.status}")
            print(f"  会话ID: {chat.conversation_id}")
            
            # 等待聊天完成
            for i in range(10):  # 最多等待10次
                if chat.status == "completed":
                    break
                elif chat.status in ["failed", "canceled"]:
                    print(f"✗ 聊天失败: {chat.last_error.msg if chat.last_error else '未知错误'}")
                    return
                
                await asyncio.sleep(1)
                chat = await coze.chat.retrieve(
                    conversation_id=chat.conversation_id,
                    chat_id=chat.id
                )
                print(f"  等待中... 状态: {chat.status}")
            
            if chat.status == "completed":
                print("✓ 聊天完成")
                
                # 获取消息
                messages = await coze.chat.messages.list(
                    conversation_id=chat.conversation_id,
                    chat_id=chat.id
                )
                
                print("消息列表:")
                async for message in messages:
                    print(f"  {message.role}: {message.type} - {message.content[:100]}...")
                    
            else:
                print(f"✗ 聊天未完成，最终状态: {chat.status}")
                
        except Exception as e:
            print(f"✗ 聊天测试失败: {e}")
            traceback.print_exc()
            
    except Exception as e:
        print(f"✗ AsyncCoze 客户端创建失败: {e}")
        traceback.print_exc()

def diagnose_sync_client():
    """诊断同步客户端"""
    print("\n" + "="*50)
    print("诊断同步客户端")
    print("="*50)
    
    try:
        # 创建同步客户端
        coze = Coze(auth=TokenAuth(token=get_coze_api_token()), base_url=get_coze_api_base())
        print("✓ Coze 客户端创建成功")
        
        # 测试简单聊天
        print(f"\n测试与Bot {COZE_BOT_ID} 的聊天...")
        try:
            # 使用最基础的 create 方法，不用 create_and_poll
            chat = coze.chat.create(
                bot_id=COZE_BOT_ID,
                user_id="test_user_sync_123",
                additional_messages=[
                    Message.build_user_question_text("你好，请简单回答一下测试"),
                ],
            )
            print(f"✓ 聊天创建成功，ID: {chat.id}")
            print(f"  状态: {chat.status}")
            print(f"  会话ID: {chat.conversation_id}")
            
            # 手动轮询聊天状态
            import time
            for i in range(30):  # 最多等待30次
                if chat.status == "completed":
                    break
                elif chat.status in ["failed", "canceled"]:
                    print(f"✗ 聊天失败: {chat.last_error.msg if chat.last_error else '未知错误'}")
                    return
                
                time.sleep(1)
                chat = coze.chat.retrieve(
                    conversation_id=chat.conversation_id,
                    chat_id=chat.id
                )
                print(f"  等待中... 状态: {chat.status}")
            
            if chat.status == "completed":
                print("✓ 聊天完成")
                
                # 尝试获取消息 - 这里可能出现 pydantic 错误
                try:
                    messages = coze.chat.messages.list(
                        conversation_id=chat.conversation_id,
                        chat_id=chat.id
                    )
                    
                    print("消息列表:")
                    for message in messages:
                        print(f"  {message.role}: {message.type} - {message.content[:100]}...")
                        
                except Exception as msg_error:
                    print(f"✗ 获取消息时出错（可能是pydantic问题）: {msg_error}")
                    # 尝试直接获取原始响应
                    print("尝试分析原始响应...")
                    traceback.print_exc()
                    
            else:
                print(f"✗ 聊天未完成，最终状态: {chat.status}")
                
        except Exception as e:
            print(f"✗ 聊天测试失败: {e}")
            traceback.print_exc()
            
    except Exception as e:
        print(f"✗ Coze 客户端创建失败: {e}")
        traceback.print_exc()

def check_dependencies():
    """检查依赖版本"""
    print("\n" + "="*50)
    print("检查依赖版本")
    print("="*50)
    
    try:
        import cozepy
        print(f"✓ cozepy: {cozepy.__version__}")
    except Exception as e:
        print(f"✗ cozepy 导入失败: {e}")
    
    try:
        import pydantic
        print(f"✓ pydantic: {pydantic.__version__}")
    except Exception as e:
        print(f"✗ pydantic 导入失败: {e}")
    
    try:
        import httpx
        print(f"✓ httpx: {httpx.__version__}")
    except Exception as e:
        print(f"✗ httpx 导入失败: {e}")

def check_configuration():
    """检查配置"""
    print("\n" + "="*50)
    print("检查配置")
    print("="*50)
    
    print(f"API Base: {get_coze_api_base()}")
    print(f"API Token: {get_coze_api_token()[:20]}...")
    print(f"Bot ID: {COZE_BOT_ID}")
    print(f"Workspace ID: {WORKSPACE_ID}")

async def main():
    """主诊断函数"""
    print("Coze API 诊断工具")
    print("="*70)
    
    # 检查依赖
    check_dependencies()
    
    # 检查配置
    check_configuration()
    
    # 诊断同步客户端
    diagnose_sync_client()
    
    # 诊断异步客户端
    await diagnose_async_client()
    
    print("\n" + "="*70)
    print("诊断完成")
    print("="*70)

if __name__ == "__main__":
    # 启用详细日志
    setup_logging(logging.DEBUG)
    asyncio.run(main()) 