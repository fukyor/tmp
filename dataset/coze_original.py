"""
This example is about how to use the non-streaming interface to start a chat request
and handle chat responses
"""

import json
import logging
import os
from typing import Optional

from cozepy import COZE_CN_BASE_URL, Coze, DeviceOAuthApp, Message, TokenAuth, setup_logging  # noqa

COZE_API_BASE="https://api.coze.cn"
COZE_API_TOKEN="pat_8EV4sFKbr9swlAylJk8yGCrVrNUPXrXrGoIbDkgqQ3xdDHC2BI2jcJWmY4pyIFM6"
COZE_BOT_ID="7513113658986135578"  # 改为字符串类型
DEBUG=False

def get_coze_api_base() -> str:
    # The default access is api.coze.cn, but if you need to access api.coze.com,
    # please use base_url to configure the api endpoint to access
    coze_api_base = COZE_API_BASE
    if coze_api_base:
        return coze_api_base

    return COZE_CN_BASE_URL  # default


def get_coze_api_token(workspace_id: Optional[str] = None) -> str:
    # Get an access_token through personal access token or oauth.
    coze_api_token = COZE_API_TOKEN
    if coze_api_token:
        return coze_api_token

    coze_api_base = get_coze_api_base()

    device_oauth_app = DeviceOAuthApp(client_id="57294420732781205987760324720643.app.coze", base_url=coze_api_base)
    device_code = device_oauth_app.get_device_code(workspace_id)
    print(f"Please Open: {device_code.verification_url} to get the access token")
    return device_oauth_app.get_access_token(device_code=device_code.device_code, poll=True).access_token


def read_questions_from_file(filename: str) -> list:
    """从文件中按行读取问题"""
    questions = []
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            for line in file:
                line = line.strip()
                if line:  # 过滤空行
                    questions.append(line)
    except FileNotFoundError:
        print(f"文件 {filename} 未找到")
        return []
    return questions


def process_question_with_coze(coze, bot_id: str, user_id: str, question: str) -> str:
    """使用coze处理单个问题并返回完整回答（非流式处理）"""
    parameters = json.loads(os.getenv("COZE_PARAMETERS") or "{}")
    
    # 使用非流式处理，直接获取完整结果
    chat_poll = coze.chat.create_and_poll(
        bot_id=bot_id,
        user_id=user_id,
        additional_messages=[
            Message.build_user_question_text(question),
        ],
        parameters=parameters,
    )
    
    # 从消息列表中提取助手的回答
    response_content = ""
    if chat_poll.messages:
        for message in chat_poll.messages:
            if message.role.value == "assistant" and message.type.value == "answer":
                response_content = message.content
                break
    
    # 检查聊天状态
    if chat_poll.chat.status.value == "failed":
        print(f"聊天失败: {chat_poll.chat.last_error.msg if chat_poll.chat.last_error else '未知错误'}")
        return ""
    elif chat_poll.chat.status.value == "requires_action":
        print(f"需要用户操作，跳过问题: {question[:30]}...")
        return ""
    
    # 显示Token使用统计
    if chat_poll.chat.usage:
        print(f"Token使用: {chat_poll.chat.usage.token_count} (输入: {chat_poll.chat.usage.input_count}, 输出: {chat_poll.chat.usage.output_count})")
    
    return response_content.strip() if response_content else ""


def save_to_jsonl(question: str, response: str, filename: str):
    """将问答对保存为指定格式的JSON并追加到文件"""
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


def main():
    """主函数"""
    # Init the Coze client through the access_token.
    coze = Coze(auth=TokenAuth(token=get_coze_api_token()), base_url=get_coze_api_base())
    
    # Create a bot instance in Coze, copy the last number from the web link as the bot's ID.
    bot_id = COZE_BOT_ID or "bot id"
    # The user id identifies the identity of a user. Developers can use a custom business ID
    # or a random string.
    user_id = "user551877790"
    # Whether to print detailed logs
    is_debug = DEBUG
    
    if is_debug:
        setup_logging(logging.DEBUG)
    
    # 从questions.txt读取问题
    questions = read_questions_from_file("questions.txt")
    if not questions:
        print("没有找到问题文件或文件为空")
        return
    
    print(f"共读取到 {len(questions)} 个问题")
    print("使用非流式处理模式")
    
    # 处理每个问题
    for i, question in enumerate(questions, 1):
        print(f"\n正在处理第 {i}/{len(questions)} 个问题: {question}")
        
        # 获取模型回答
        response = process_question_with_coze(coze, bot_id, user_id, question)
        
        if response:
            # 保存到format.jsonl
            save_to_jsonl(question, response, "format.jsonl")
            print(f"已保存到 format.jsonl")
        else:
            print(f"问题处理失败，跳过: {question}")
    
    print(f"\n所有问题处理完成！结果已保存到 format.jsonl")


if __name__ == "__main__":
    main() 