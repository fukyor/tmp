#!/bin/bash

# 设置CUDA设备
export CUDA_VISIBLE_DEVICES=0

# 检查NVIDIA驱动和GPU状态
echo "检查NVIDIA驱动和GPU状态..."
if command -v nvidia-smi &> /dev/null; then
    nvidia-smi
else
    echo "警告: nvidia-smi 命令不可用，可能未安装NVIDIA驱动或不在PATH中"
fi

# 安装ms-swift（如果尚未安装）
# pip install ms-swift -U

# 运行微调脚本
echo "开始使用ms-swift微调Qwen/Qwen2.5-0.5B-Instruct..."
python train.py

# 完成后进行推理（训练完成后取消注释并修改checkpoint路径）
# echo "训练完成，开始推理测试..."
# swift infer \
#     --adapters output/vx-xxx/checkpoint-xxx \
#     --stream true \
#     --temperature 0 \
#     --max_new_tokens 2048 