# Qwen/Qwen2.5-0.5B-Instruct 微调指南

这个项目提供了使用ms-swift框架微调Qwen/Qwen2.5-0.5B-Instruct模型的脚本。

## 环境准备

首先，确保您已经安装了ms-swift：

```bash
pip install ms-swift -U
```

其他依赖项：
- Python >= 3.10
- PyTorch >= 2.0
- Transformers >= 4.37
- ModelScope >= 1.23

## 数据准备

您可以使用ModelScope提供的预设数据集，或者准备自己的数据集。自定义数据集格式参考[ms-swift文档](https://swift.readthedocs.io/zh-cn/latest/Customization/%E8%87%AA%E5%AE%9A%E4%B9%89%E6%95%B0%E6%8D%AE%E9%9B%86.html)。

## 使用方法

### 运行微调

直接运行微调脚本：

```bash
python train.py
```

这将使用`sft_main`函数和脚本中预设的参数微调Qwen/Qwen2.5-0.5B-Instruct模型。

### 自定义参数

要自定义训练参数，请直接编辑`train.py`脚本中的`TrainArguments`对象：

```python
train_args = TrainArguments(
    # 模型参数
    model='Qwen/Qwen2.5-0.5B-Instruct',  # 模型ID或路径
    torch_dtype='bfloat16',  # 模型的torch数据类型
    
    # 数据集参数
    dataset=['AI-ModelScope/alpaca-gpt4-data-zh#1000'],  # 训练数据集
    system='You are a helpful assistant.',  # 系统提示词
    max_length=2048,  # 最大序列长度
    
    # 微调方法参数
    train_type='lora',  # 训练类型：lora, qlora, full等
    lora_rank=8,  # LoRA秩
    lora_alpha=32,  # LoRA alpha
    target_modules='all-linear',  # 目标模块
    
    # 训练参数
    output_dir='output',  # 输出目录
    num_train_epochs=3,  # 训练轮数
    # ... 其他参数 ...
)
```

### 多个数据集

要使用多个数据集，请在`dataset`参数中添加多个数据集ID：

```python
train_args = TrainArguments(
    # ...
    dataset=[
        'AI-ModelScope/alpaca-gpt4-data-zh#500',
        'AI-ModelScope/alpaca-gpt4-data-en#500',
        'swift/self-cognition#500'
    ],
    # ...
)
```

## 微调后的模型

训练完成后，模型将保存在`output_dir`指定的目录中（默认为`output`）。您可以使用以下命令进行推理：

```bash
swift infer \
    --adapters output/vx-xxx/checkpoint-xxx \
    --stream true \
    --temperature 0 \
    --max_new_tokens 2048
```

## 资源需求

Qwen2.5-0.5B-Instruct是一个轻量级模型，使用LoRA微调方式，对硬件要求不高：
- 显存：约4-5GB
- 硬盘空间：约2-3GB（包括模型和数据集）

## 主要参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| model | 模型ID或路径 | Qwen/Qwen2.5-0.5B-Instruct |
| dataset | 数据集名称（列表） | ['AI-ModelScope/alpaca-gpt4-data-zh#1000'] |
| output_dir | 输出目录 | output |
| train_type | 训练类型 | lora |
| torch_dtype | 模型的torch数据类型 | bfloat16 |
| num_train_epochs | 训练轮数 | 3 |
| per_device_train_batch_size | 每个设备的训练批大小 | 2 |
| per_device_eval_batch_size | 每个设备的评估批大小 | 2 |
| max_length | 最大序列长度 | 2048 |
| learning_rate | 学习率 | 5e-5 |
| lora_rank | LoRA秩 | 8 |
| lora_alpha | LoRA alpha | 32 |
| gradient_accumulation_steps | 梯度累积步骤 | 8 |
| system | 系统提示词 | You are a helpful assistant. |
| use_hf | 是否使用HuggingFace而非ModelScope | False | 