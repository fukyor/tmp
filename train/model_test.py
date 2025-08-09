import os
import argparse
from swift.llm import (
    PtEngine, RequestConfig, safe_snapshot_download, get_model_tokenizer, get_template, InferRequest
)
from swift.tuners import Swift

def load_system_prompt(system_arg):
    """加载系统提示词，支持文件和直接文本"""
    if system_arg is None:
        return None
    
    # 检查是否是文件路径（以.txt结尾）
    if system_arg.endswith('.txt') and os.path.exists(system_arg):
        print(f"从文件加载系统提示词: {system_arg}")
        with open(system_arg, 'r', encoding='utf-8') as f:
            system_prompt = f.read().strip()
        print(f"系统提示词长度: {len(system_prompt)} 字符")
        return system_prompt
    else:
        # 直接使用文本
        return system_arg

# 参数设置
parser = argparse.ArgumentParser(description='调用微调后的模型进行推理')
parser.add_argument('--model', type=str, default='Qwen/Qwen2.5-0.5B-Instruct', help='基础模型名称')
parser.add_argument('--checkpoint_dir', type=str, required=True, help='微调后的检查点路径')
parser.add_argument('--template_type', type=str, default=None, help='对话模板类型')
parser.add_argument('--default_system', type=str, default='syp.txt', help='系统提示词或文件路径（默认从syp.txt读取）')
parser.add_argument('--max_tokens', type=int, default=512, help='生成的最大token数')
parser.add_argument('--temperature', type=float, default=0, help='温度参数')
parser.add_argument('--device', type=str, default='0', help='GPU设备ID')
parser.add_argument('--stream', type=bool, default=False, help='是否流式输出')
args = parser.parse_args()

# 环境设置
os.environ['CUDA_VISIBLE_DEVICES'] = args.device
print(f"使用设备: {args.device}")

# 资源加载
print(f"加载模型: {args.model} 和检查点: {args.checkpoint_dir}")
model, tokenizer = get_model_tokenizer(args.model)
model = Swift.from_pretrained(model, args.checkpoint_dir)

# 配置模板
template_type = args.template_type or model.model_meta.template if hasattr(model, 'model_meta') else None
system_prompt = load_system_prompt(args.default_system)
template = get_template(template_type, tokenizer, default_system=system_prompt)
print(f"使用模板: {template_type}")

# 创建推理引擎
engine = PtEngine.from_model_template(model, template, max_batch_size=2)
request_config = RequestConfig(max_tokens=args.max_tokens, temperature=args.temperature)

# 准备测试查询
test_queries = [
    "你好，你是谁",
    "重庆理工大学是一所什么学校"
]

# 执行推理
print("开始执行推理...")
for i, query in enumerate(test_queries):
    print(f"\n测试查询 {i+1}: {query}")
    infer_request = InferRequest(messages=[{'role': 'user', 'content': query}])
    response = engine.infer([infer_request], request_config)
    print(f"回复: {response[0].choices[0].message.content}")

print("\n推理完成。")