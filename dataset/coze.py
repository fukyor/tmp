"""
基于官方AsyncCoze SDK的异步非流式聊天处理
支持高并发处理多个问题，提高效率
"""

import asyncio
import json
import logging
import os
import time
from typing import List, Optional

from cozepy import COZE_CN_BASE_URL, AsyncCoze, DeviceOAuthApp, Message, AsyncTokenAuth, setup_logging

# ============================================================================
# 配置参数区域 - 所有可选配置都在这里，便于修改
# ============================================================================

# API配置
COZE_API_BASE = "https://api.coze.cn"
COZE_API_TOKEN = "pat_8EV4sFKbr9swlAylJk8yGCrVrNUPXrXrGoIbDkgqQ3xdDHC2BI2jcJWmY4pyIFM6"
COZE_BOT_ID = "7510488907680186387"

# 并发配置
MAX_CONCURRENT_REQUESTS = 50        # 最大并发请求数
MAX_POLL_ATTEMPTS = 30             # 每个问题最大轮询次数
POLL_INTERVAL = 1                  # 轮询间隔（秒）
CONCURRENT_BATCH_DELAY = 2         # 批次间延迟（秒），避免过度请求

# 文件配置
INPUT_FILE = "questions.txt"       # 输入问题文件
OUTPUT_FILE = "format.jsonl"       # 输出结果文件

# 用户配置
USER_ID_PREFIX = "async_user"      # 用户ID前缀
DEBUG = False                      # 是否开启调试日志

# ============================================================================
# 核心功能函数
# ============================================================================

def get_coze_api_base() -> str:
    """获取API基础URL"""
    coze_api_base = COZE_API_BASE
    if coze_api_base:
        return coze_api_base
    return COZE_CN_BASE_URL


def get_coze_api_token(workspace_id: Optional[str] = None) -> str:
    """获取API Token"""
    coze_api_token = COZE_API_TOKEN
    if coze_api_token:
        return coze_api_token

    coze_api_base = get_coze_api_base()
    device_oauth_app = DeviceOAuthApp(client_id="57294420732781205987760324720643.app.coze", base_url=coze_api_base)
    device_code = device_oauth_app.get_device_code(workspace_id)
    print(f"Please Open: {device_code.verification_url} to get the access token")
    return device_oauth_app.get_access_token(device_code=device_code.device_code, poll=True).access_token


def read_questions_from_file(filename: str) -> List[str]:
    """从文件中按行读取问题"""
    questions = []
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            for line in file:
                line = line.strip()
                if line:
                    questions.append(line)
    except FileNotFoundError:
        print(f"文件 {filename} 未找到")
        return []
    return questions


async def process_single_question_async(coze_client: AsyncCoze, bot_id: str, user_id: str, question: str, index: int) -> tuple:
    """
    异步处理单个问题
    返回: (问题索引, 问题内容, 回答内容, 处理时间, 是否成功)
    """
    start_time = time.time()
    
    try:
        parameters = json.loads(os.getenv("COZE_PARAMETERS") or "{}")
        
        # 使用官方AsyncCoze的create方法
        chat = await coze_client.chat.create(
            bot_id=bot_id,
            user_id=f"{user_id}_{index}",
            additional_messages=[
                Message.build_user_question_text(question),
            ],
            parameters=parameters,
        )
        
        # 实现轮询等待聊天完成
        for _ in range(MAX_POLL_ATTEMPTS):
            if chat.status == "completed":
                break
            elif chat.status in ["failed", "canceled"]:
                error_msg = chat.last_error.msg if chat.last_error else '聊天失败或被取消'
                return (index, question, f"失败: {error_msg}", time.time() - start_time, False)
            elif chat.status == "requires_action":
                return (index, question, "需要用户操作", time.time() - start_time, False)
            
            # 等待后重新查询状态
            await asyncio.sleep(POLL_INTERVAL)
            chat = await coze_client.chat.retrieve(
                conversation_id=chat.conversation_id,
                chat_id=chat.id
            )
        
        # 获取聊天消息
        messages = await coze_client.chat.messages.list(
            conversation_id=chat.conversation_id,
            chat_id=chat.id
        )
        
        response_content = ""
        if messages:
            for message in messages:
                if message.role.value == "assistant" and message.type.value == "answer":
                    response_content = message.content
                    break
        
        processing_time = time.time() - start_time
        
        # 显示Token使用统计
        if chat.usage:
            print(f"Token使用 [问题{index+1}]: {chat.usage.token_count} (输入: {chat.usage.input_count}, 输出: {chat.usage.output_count})")
        
        # 检查最终聊天状态
        if chat.status.value == "failed":
            error_msg = chat.last_error.msg if chat.last_error else '未知错误'
            return (index, question, f"失败: {error_msg}", processing_time, False)
        elif chat.status.value == "requires_action":
            return (index, question, "需要用户操作", processing_time, False)
        
        return (index, question, response_content.strip() if response_content else "", processing_time, True)
        
    except Exception as e:
        processing_time = time.time() - start_time
        return (index, question, f"异常: {str(e)}", processing_time, False)


async def process_questions_concurrently(questions: List[str]) -> List[tuple]:
    """
    并发处理所有问题 - 使用async context manager确保资源正确清理
    """
    print(f"开始异步并发处理 - 最大并发数: {MAX_CONCURRENT_REQUESTS}")
    
    # 使用自定义的异步HTTP客户端，需要从cozepy导入
    from cozepy.request import AsyncHTTPClient
    async_http_client = AsyncHTTPClient()
    
    try:
        # 初始化异步客户端
        coze = AsyncCoze(
            auth=AsyncTokenAuth(token=get_coze_api_token()), 
            base_url=get_coze_api_base(),
            http_client=async_http_client
        )
        bot_id = COZE_BOT_ID
        user_id = USER_ID_PREFIX
        
        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        
        async def process_with_semaphore(question: str, index: int):
            async with semaphore:
                return await process_single_question_async(coze, bot_id, user_id, question, index)
        
        # 分批处理，避免过度并发
        batch_size = MAX_CONCURRENT_REQUESTS * 2  # 每批处理量
        all_results = []
        
        for i in range(0, len(questions), batch_size):
            batch = questions[i:i + batch_size]
            batch_start_idx = i
            
            print(f"\n处理批次 {i//batch_size + 1}: 问题 {batch_start_idx + 1}-{batch_start_idx + len(batch)}")
            
            # 创建当前批次的任务
            tasks = [
                process_with_semaphore(question, batch_start_idx + j)
                for j, question in enumerate(batch)
            ]
            
            # 并发执行当前批次
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果并显示进度
            for result in batch_results:
                if isinstance(result, Exception):
                    print(f"任务执行异常: {result}")
                    all_results.append((0, "异常任务", str(result), 0, False))
                else:
                    all_results.append(result)
                    
                    # 实时显示进度
                    question_index, question, response, proc_time, success = result
                    status = "✓" if success else "✗"
                    print(f"{status} 问题 {question_index + 1}: {question[:30]}... ({proc_time:.2f}s)")
            
            # 批次间延迟
            if i + batch_size < len(questions):
                print(f"等待 {CONCURRENT_BATCH_DELAY} 秒后处理下一批次...")
                await asyncio.sleep(CONCURRENT_BATCH_DELAY)
        
        return all_results
    
    finally:
        # 确保正确关闭异步HTTP客户端
        await async_http_client.aclose()


def save_to_jsonl(question: str, response: str, filename: str):
    """将问答对保存为指定格式的JSON并追加到文件"""
    # 过滤无效回答
    if not response or "对不起，我没有找到相关内容" in response:
        return False
    data = {
        "messages": [
            {
                "role": "user",
                "content": question
            },
            {
                "role": "assistant",
                "content": response
            }
        ]
    }
    
    # 追加到文件
    with open(filename, 'a', encoding='utf-8') as file:
        file.write(json.dumps(data, ensure_ascii=False) + '\n')
    return True


async def main():
    """主函数 - 异步版本"""
    if DEBUG:
        setup_logging(logging.DEBUG)
    
    print("="*60)
    print("Coze异步并发聊天处理器")
    print("="*60)
    print(f"配置信息:")
    print(f"  - 最大并发数: {MAX_CONCURRENT_REQUESTS}")
    print(f"  - 轮询配置: {MAX_POLL_ATTEMPTS}次，间隔{POLL_INTERVAL}秒")
    print(f"  - 输入文件: {INPUT_FILE}")
    print(f"  - 输出文件: {OUTPUT_FILE}")
    print(f"  - 批次延迟: {CONCURRENT_BATCH_DELAY}秒")
    print("="*60)
    
    # 读取问题
    questions = read_questions_from_file(INPUT_FILE)
    if not questions:
        print("没有找到问题文件或文件为空")
        return
    
    print(f"共读取到 {len(questions)} 个问题")
    
    # 记录开始时间
    start_time = time.time()
    
    # 异步并发处理所有问题
    results = await process_questions_concurrently(questions)
    
    # 处理结果和统计
    total_time = time.time() - start_time
    success_count = sum(1 for r in results if r[4])
    failure_count = len(results) - success_count
    
    print(f"\n{'='*60}")
    print("处理完成统计")
    print(f"{'='*60}")
    print(f"总耗时: {total_time:.2f}秒")
    print(f"成功处理: {success_count}/{len(results)} ({success_count/len(results)*100:.1f}%)")
    print(f"失败数量: {failure_count}")
    print(f"平均每题耗时: {total_time/len(results):.2f}秒")
    
    # 保存成功的结果
    saved_count = 0
    for result in results:
        question_index, question, response, proc_time, success = result
        if success and response:
            if save_to_jsonl(question, response, OUTPUT_FILE):
                saved_count += 1
    
    print(f"已保存 {saved_count} 条有效结果到 {OUTPUT_FILE}")
    print(f"\n异步并发处理完成！")
    
    # 等待一小段时间确保所有异步资源正确清理
    await asyncio.sleep(0.1)


if __name__ == "__main__":
    asyncio.run(main()) 