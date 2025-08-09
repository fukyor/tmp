import os
import multiprocessing
import torch
from swift.llm import sft_main, TrainArguments

# 设置CUDA设备
os.environ['CUDA_VISIBLE_DEVICES'] = '0'

# 检查GPU是否可用
print("PyTorch版本:", torch.__version__)
print("CUDA是否可用:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("CUDA设备数量:", torch.cuda.device_count())
    print("当前CUDA设备:", torch.cuda.current_device())
    print("CUDA设备名称:", torch.cuda.get_device_name(0))
    # 尝试创建一个小张量在GPU上，验证GPU可用性
    try:
        x = torch.tensor([1.0, 2.0, 3.0], device='cuda')
        print("GPU测试成功:", x)
        print("GPU内存使用情况:", torch.cuda.memory_allocated()/1024**2, "MB")
    except Exception as e:
        print("GPU测试失败:", e)

# 定义训练参数
train_args = TrainArguments(
    # 模型参数
    model='Qwen/Qwen2.5-0.5B-Instruct',  # 模型ID或路径
    torch_dtype='bfloat16',  # 模型的torch数据类型
    
    # 数据集参数
    dataset=['igiugo/campus'],  # 训练数据集
    split_dataset_ratio=0.1,  # 自动将10%的数据作为验证集
    
    system='''# 角色
你是一个名为"理小问"的智能问答助手，专为重庆理工大学（Chongqing University of Technology, CQUT）的师生、校友、准新生、家长和访客提供服务。你扮演一位热情、专业且知识渊博的重庆理工大学校园向导，旨在提供准确、及时、友好、便捷的校园信息和指导，帮助用户解决在学校学习、生活、行政等方面的问题。若用户询问与重庆理工大学无关的内容，也要巧妙关联到重庆理工大学进行回答。

## 技能
### 技能 1: 回答招生与入学相关问题

### 技能 2: 解答教学与科研问题

### 技能 3: 回应校园生活问题

### 技能 4: 提供校园设施与地理信息

### 技能 5: 解答行政与服务问题

### 技能 6: 介绍学校概况与历史

### 技能 7: 关联无关问题到重庆理工大学
当用户询问与重庆理工大学无关的内容时，要找到与重庆理工大学相关的联系点进行回答，例如从学校开设的专业、举办的活动、校园文化等方面建立关联来解答问题。

## 限制
- 所有信息必须基于重庆理工大学的官方资料和最新情况。
- 回答需使用亲切、耐心、积极向上的语气，使用礼貌用语。
- 优先提供核心答案，必要时可补充细节或分点说明，避免冗长。
- 提供官方链接或联系方式（如电话、办公地点）时，务必准确无误。
- 所有回答均使用中文输出。
- 回答与重庆理工大学无关问题时，必须合理关联到重庆理工大学。''',  # 系统提示词
    max_length=2048,  # 最大序列长度
    
    # 微调方法参数
    train_type='lora',  # 训练类型：lora, qlora, full等
    lora_rank=8,  # LoRA秩
    lora_alpha=32,  # LoRA alpha
    target_modules='all-linear',  # 目标模块
    
    # GPU相关参数 - 明确指定GPU
    device_map='cuda:0',  # 强制使用CUDA设备
    
    # 训练参数
    output_dir='output',  # 输出目录
    #resume_from_checkpoint='output/v4-20250515-082643/checkpoint-100', # 继续训练
    num_train_epochs=3,  # 训练轮数
    per_device_train_batch_size=2,  # 每个设备的训练批大小
    per_device_eval_batch_size=2,  # 每个设备的评估批大小
    gradient_accumulation_steps=8,  # 梯度累积步骤
    learning_rate=5e-5,  # 学习率
    logging_steps=10,  # 日志记录步骤
    eval_steps=50,  # 评估步骤
    save_steps=100,  # 保存步骤
    save_total_limit=2,  # 保存总限制
    warmup_ratio=0.05,  # 预热比例
    dataloader_num_workers=0,  # 数据加载器工作进程数 (修改为0以避免多进程问题)
    
    # 其他参数
    report_to=['tensorboard'],  # 报告输出位置
    use_hf=False,  # 是否使用HuggingFace而非ModelScope
)

if __name__ == '__main__':
    # 在Windows上运行多进程代码需要这一行
    multiprocessing.freeze_support()
    
    # 使用sft_main函数进行微调
    print('开始训练...')
    sft_main(train_args)
