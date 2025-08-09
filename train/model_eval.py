#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
使用PtEngine对微调后的模型进行验证评估
该脚本将读取val_dataset.jsonl验证集，对微调后的模型进行推理评估
"""

import os
import argparse
import json
import time
import random
from datetime import datetime
import torch
import numpy as np
from tqdm import tqdm
from rouge_chinese import Rouge
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from swift.llm import (
    PtEngine, RequestConfig, safe_snapshot_download, 
    get_model_tokenizer, get_template, InferRequest
)
from swift.tuners import Swift
from swift.utils import get_logger, get_seed

# 设置日志
logger = get_logger()

def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="微调模型评估")
    
    # 基本参数
    parser.add_argument("--model", type=str, default='Qwen/Qwen2.5-0.5B-Instruct', help="基础模型ID或路径")
    parser.add_argument("--adapters", type=str, required=True, help="训练生成的适配器路径，如output/vx-xxx/checkpoint-xxx")
    parser.add_argument("--template_type", type=str, default=None, help="对话模板类型，默认使用模型对应的模板")
    parser.add_argument("--system", type=str, default='syp.txt', help="系统提示词，或提示词文件路径（默认从syp.txt读取）")
    parser.add_argument("--val_dataset", type=str, required=True, help="验证数据集文件路径如 output/v4-20250515-082643/val_dataset.jsonl")
    parser.add_argument("--output_dir", type=str, default="eval_output", help="评估结果输出目录")
    
    # 推理引擎参数
    parser.add_argument("--temperature", type=float, default=0.0, help="采样温度")
    parser.add_argument("--max_new_tokens", type=int, default=512, help="生成的最大token数量")
    parser.add_argument("--max_batch_size", type=int, default=4, help="批处理大小")
    
    # 设备参数
    parser.add_argument("--device", type=str, default="cuda:0" if torch.cuda.is_available() else "cpu", 
                        help="运行设备")
    parser.add_argument("--torch_dtype", type=str, default="bfloat16", 
                        choices=["float32", "float16", "bfloat16"], 
                        help="模型权重精度")
    
    return parser.parse_args()

def load_system_prompt(system_arg):
    """加载系统提示词，支持文件和直接文本"""
    if system_arg is None:
        return None
    
    # 检查是否是文件路径（以.txt结尾）
    if system_arg.endswith('.txt') and os.path.exists(system_arg):
        logger.info(f"从文件加载系统提示词: {system_arg}")
        with open(system_arg, 'r', encoding='utf-8') as f:
            system_prompt = f.read().strip()
        logger.info(f"系统提示词长度: {len(system_prompt)} 字符")
        return system_prompt
    else:
        # 直接使用文本
        return system_arg

def read_jsonl(file_path):
    """读取jsonl文件"""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            data.append(json.loads(line))
    return data

def calculate_metrics(references, predictions):
    """计算评估指标"""
    rouge = Rouge()
    
    # 确保输入是非空的
    valid_pairs = [(ref, pred) for ref, pred in zip(references, predictions) 
                   if len(ref) > 0 and len(pred) > 0]
    
    if not valid_pairs:
        return {
            "rouge-1": 0.0,
            "rouge-2": 0.0,
            "rouge-l": 0.0,
            "bleu-4": 0.0
        }
    
    valid_refs, valid_preds = zip(*valid_pairs)
    
    # 计算ROUGE分数
    rouge_scores = rouge.get_scores(valid_preds, valid_refs, avg=True)
    
    # 计算BLEU分数
    smooth = SmoothingFunction().method1
    bleu_scores = []
    
    for ref, pred in zip(valid_refs, valid_preds):
        if len(pred) == 0:
            continue
        # 将参考和预测分割为词汇单位
        ref_tokens = list(ref)
        pred_tokens = list(pred)
        # 计算BLEU分数
        score = sentence_bleu([ref_tokens], pred_tokens, 
                             weights=(0.25, 0.25, 0.25, 0.25), 
                             smoothing_function=smooth)
        bleu_scores.append(score)
    
    avg_bleu = np.mean(bleu_scores) if bleu_scores else 0.0
    
    return {
        "rouge-1": rouge_scores["rouge-1"]["f"],
        "rouge-2": rouge_scores["rouge-2"]["f"],
        "rouge-l": rouge_scores["rouge-l"]["f"],
        "bleu-4": avg_bleu
    }

def batch_inference(engine, val_data, request_config, max_batch_size):
    """批量推理处理"""
    references = []  # 存储参考回复
    predictions = []  # 存储模型预测
    
    # 准备批处理
    for i in range(0, len(val_data), max_batch_size):
        batch_data = val_data[i:i+max_batch_size]
        batch_requests = []
        batch_refs = []
        
        for item in batch_data:
            messages = item["messages"]
            user_msg = next(msg for msg in messages if msg["role"] == "user")
            assistant_msg = next(msg for msg in messages if msg["role"] == "assistant")
            
            # 构建推理请求
            infer_request = InferRequest(messages=[{"role": "user", "content": user_msg["content"]}])
            batch_requests.append(infer_request)
            batch_refs.append(assistant_msg["content"])
        
        # 执行批量推理
        try:
            responses = engine.infer(batch_requests, request_config)
            
            # 处理结果
            for response, ref in zip(responses, batch_refs):
                model_output = response.choices[0].message.content
                references.append(ref)
                predictions.append(model_output)
                
        except Exception as e:
            logger.error(f"批处理推理错误: {e}")
            # 在错误情况下添加空预测
            for ref in batch_refs:
                references.append(ref)
                predictions.append("")
    
    return references, predictions

def main():
    """主函数"""
    # 1. 参数先行
    args = parse_args()
    logger.info(f"评估参数: {args}")
    
    # 检查适配器路径是否存在
    if not os.path.exists(args.adapters):
        logger.error(f"适配器路径不存在: {args.adapters}")
        raise FileNotFoundError(f"适配器路径不存在: {args.adapters}")
    
    # 自动设置随机种子
    seed = get_seed()
    logger.info(f"使用随机种子: {seed}")
    
    # 设置其他随机种子
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    
    # 确保输出目录存在
    os.makedirs(args.output_dir, exist_ok=True)
    
    # 2. 环境设置
    logger.info(f"设备: {args.device}")
    logger.info(f"PyTorch版本: {torch.__version__}")
    logger.info(f"CUDA是否可用: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        logger.info(f"CUDA设备数量: {torch.cuda.device_count()}")
        logger.info(f"当前CUDA设备: {torch.cuda.current_device()}")
        logger.info(f"当前CUDA设备名称: {torch.cuda.get_device_name(0)}")
        # 强制选择GPU
        torch.cuda.set_device(0)
    
    # 3. 加载验证数据集
    logger.info(f"加载验证数据集: {args.val_dataset}")
    val_data = read_jsonl(args.val_dataset)
    logger.info(f"验证集样本数量: {len(val_data)}")
    
    # 4. 加载模型和对话模板
    logger.info(f"加载基础模型: {args.model}")
    logger.info(f"加载微调适配器: {args.adapters}")
    # 加载模型和tokenizer
    torch_dtype = getattr(torch, args.torch_dtype)
    
    # 5. 初始化PtEngine推理引擎
    start_loading_time = time.time()
    logger.info("使用PtEngine推理引擎")
    
    # 使用PtEngine
    model, tokenizer = get_model_tokenizer(args.model, torch_dtype=torch_dtype)
    
    # 加载LoRA权重（必需）
    logger.info(f"加载适配器: {args.adapters}")
    model = Swift.from_pretrained(model, args.adapters)
    
    # 获取对话模板
    template_type = args.template_type or (model.model_meta.template if hasattr(model, 'model_meta') else 'default')
    logger.info(f"使用对话模板: {template_type}")
    template = get_template(template_type, tokenizer, default_system=load_system_prompt(args.system))
    
    # 初始化PtEngine
    engine = PtEngine.from_model_template(model, template, max_batch_size=args.max_batch_size)
    
    loading_time = time.time() - start_loading_time
    logger.info(f"模型加载时间: {loading_time:.2f}秒")
    logger.info(f"使用对话模板: {template_type}")
    
    request_config = RequestConfig(max_tokens=args.max_new_tokens, temperature=args.temperature)
    
    # 6. 执行评估
    logger.info("开始评估...")
    start_time = datetime.now()
    
    # 使用批量推理
    references, predictions = batch_inference(engine, val_data, request_config, args.max_batch_size)
    
    # 7. 计算评估指标
    logger.info("计算评估指标...")
    metrics = calculate_metrics(references, predictions)
    
    # 8. 保存结果
    end_time = datetime.now()
    duration = end_time - start_time
    
    results = {
        "model": args.model,
        "adapters": args.adapters,
        "template_type": template_type,
        "val_dataset": args.val_dataset,
        "sample_count": len(val_data),
        "metrics": metrics,
        "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
        "duration_seconds": duration.total_seconds(),
        "model_loading_seconds": loading_time,
        "infer_backend": "pt",
        "batch_size": args.max_batch_size,
        "random_seed": seed
    }
    
    # 保存详细结果
    detailed_results = []
    for i, (ref, pred) in enumerate(zip(references, predictions)):
        detailed_results.append({
            "sample_id": i,
            "user_input": val_data[i]["messages"][0]["content"],
            "reference": ref,
            "prediction": pred
        })
    
    # 创建结果输出路径
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = os.path.join(args.output_dir, f"pt_eval_results_{timestamp}.json")
    detailed_file = os.path.join(args.output_dir, f"pt_eval_detailed_{timestamp}.json")
    
    # 保存结果
    with open(result_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    with open(detailed_file, "w", encoding="utf-8") as f:
        json.dump(detailed_results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"评估结束，总耗时: {duration}")
    logger.info(f"结果摘要已保存到: {result_file}")
    logger.info(f"详细结果已保存到: {detailed_file}")
    
    # 打印评估指标摘要
    logger.info("评估指标摘要:")
    for metric_name, value in metrics.items():
        logger.info(f"  {metric_name}: {value:.4f}")
    
    logger.info(f"推理速度: {len(val_data) / duration.total_seconds():.2f} 样本/秒")

if __name__ == "__main__":
    main()
