# model_eval.py 参数使用说明

## 简介

model_eval.py 是一个用于评估微调模型性能的脚本，使用PtEngine对微调后的模型进行验证评估。该脚本会读取val_dataset.jsonl验证集，对微调后的模型进行推理评估，并计算相关的评估指标。

**注意：此脚本专门用于评估微调后的模型，必须提供适配器路径。**

## 参数分组

### 基本参数

| 参数名 | 类型 | 默认值 | 说明 |
|-------|------|-------|------|
| `--model` | str | 必填 | 基础模型ID或路径 |
| `--adapters` | str | 必填 | 训练生成的适配器路径，如output/vx-xxx/checkpoint-xxx |
| `--template_type` | str | None | 对话模板类型，默认使用模型对应的模板 |
| `--system` | str | None | 系统提示词 |
| `--val_dataset` | str | "output/v4-20250515-082643/val_dataset.jsonl" | 验证数据集文件路径 |
| `--output_dir` | str | "eval_output" | 评估结果输出目录 |

### 推理引擎参数

| 参数名 | 类型 | 默认值 | 说明 |
|-------|------|-------|------|
| `--temperature` | float | 0.0 | 采样温度 |
| `--max_new_tokens` | int | 512 | 生成的最大token数量 |
| `--max_batch_size` | int | 4 | 批处理大小 |

### 设备参数

| 参数名 | 类型 | 默认值 | 说明 |
|-------|------|-------|------|
| `--device` | str | "cuda:0"或"cpu" | 运行设备，默认使用CUDA（如可用） |
| `--torch_dtype` | str | "bfloat16" | 模型权重精度，可选"float32"、"float16"、"bfloat16" |

## 使用示例

### 基本微调模型评估

```bash
# 基础评估命令
python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-100 \
    --val_dataset output/v4-20250515-082643/val_dataset.jsonl

# 使用默认验证集评估（如果验证集路径匹配默认值）
python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-100
```

### 自定义参数评估

```bash
# 自定义生成参数
python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-100 \
    --val_dataset output/v4-20250515-082643/val_dataset.jsonl \
    --temperature 0.1 \
    --max_new_tokens 1024 \
    --max_batch_size 8 \
    --torch_dtype float16
```

### 高级配置示例

```bash
# 使用自定义模板和系统提示词
python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-100 \
    --template_type qwen \
    --system "你是一个有用的AI助手。" \
    --val_dataset output/v4-20250515-082643/val_dataset.jsonl \
    --output_dir custom_eval_output

# 评估不同检查点
python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-50 \
    --val_dataset output/v4-20250515-082643/val_dataset.jsonl \
    --output_dir eval_checkpoint_50

python model_eval.py \
    --model Qwen/Qwen2.5-0.5B-Instruct \
    --adapters output/v4-20250515-082643/checkpoint-100 \
    --val_dataset output/v4-20250515-082643/val_dataset.jsonl \
    --output_dir eval_checkpoint_100
```

## 评估输出

脚本会在指定的输出目录（默认为"eval_output"）生成两个文件：
1. `pt_eval_results_{timestamp}.json` - 包含评估指标摘要
2. `pt_eval_detailed_{timestamp}.json` - 包含详细的样本级别评估结果

### 评估指标说明

评估指标包括：
- **ROUGE-1**：基于单词重叠的相似度指标
- **ROUGE-2**：基于双词组重叠的相似度指标  
- **ROUGE-L**：基于最长公共子序列的相似度指标
- **BLEU-4**：基于n-gram重叠的相似度指标

### 输出文件格式

**评估摘要文件** (`pt_eval_results_{timestamp}.json`)：
```json
{
    "model": "模型路径",
    "adapters": "适配器路径",
    "template_type": "模板类型",
    "val_dataset": "验证集路径",
    "sample_count": 样本数量,
    "metrics": {
        "rouge-1": 0.xxxx,
        "rouge-2": 0.xxxx,
        "rouge-l": 0.xxxx,
        "bleu-4": 0.xxxx
    },
    "start_time": "开始时间",
    "end_time": "结束时间",
    "duration_seconds": 耗时秒数,
    "model_loading_seconds": 模型加载耗时,
    "infer_backend": "pt",
    "batch_size": 批处理大小,
    "random_seed": 随机种子
}
```

**详细结果文件** (`pt_eval_detailed_{timestamp}.json`)：
```json
[
    {
        "sample_id": 样本ID,
        "user_input": "用户输入",
        "reference": "参考回答",
        "prediction": "模型预测"
    },
    ...
]
```

## 注意事项

1. **适配器路径必填**：脚本会检查适配器路径是否存在，如果不存在会报错退出
2. **验证集格式**：验证集必须是JSONL格式，每行包含messages字段
3. **输出目录**：如果输出目录不存在，脚本会自动创建
4. **GPU内存**：建议根据可用GPU内存调整batch_size和torch_dtype参数
5. **结果比较**：可以通过评估不同检查点来选择最佳模型