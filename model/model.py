# ========== 可配置参数 ==========
BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"  # 基础模型
ADAPTER_MODEL = "igiugo/campus"  # ModelScope上的适配器路径 (用于下载)
MODEL_CACHE_DIR = "C:/Users/Administrator/.cache/modelscope/hub/models"  # 模型下载路径
INFER_BACKEND = "pt"  # pt/lmdeploy
HOST = "0.0.0.0"
PORT = 8000
MAX_MODEL_LEN = 8192
SERVED_MODEL_NAME = "igiugo/campus"  # API服务对外暴露的模型名称 (与ADAPTER_MODEL保持一致)
USE_HF = False  # 使用ModelScope下载


import os
from swift.llm import deploy_main, DeployArguments, safe_snapshot_download

def check_gpu_environment():
    """检测GPU环境"""
    try:
        import torch
        if torch.cuda.is_available():
            print(f"检测到GPU: {torch.cuda.get_device_name()}")
            return True
        else:
            print("未检测到可用GPU，将使用CPU模式")
            return False
    except ImportError:
        print("PyTorch未安装")
        return False



def download_models():
    """从ModelScope下载基础模型和适配器到指定路径"""
    # 创建下载目录
    os.makedirs(MODEL_CACHE_DIR, exist_ok=True)
    
    print(f"正在下载基础模型: {BASE_MODEL}")
    print(f"下载路径: {MODEL_CACHE_DIR}")
    base_model_dir = safe_snapshot_download(
        BASE_MODEL, 
        use_hf=USE_HF, 
        hub_token="560ae690-6c70-45f7-be62-0e45cb1af928",
        cache_dir=MODEL_CACHE_DIR
    )
    print(f"基础模型下载完成: {base_model_dir}")
    
    print(f"正在下载适配器: {ADAPTER_MODEL}")
    adapter_dir = safe_snapshot_download(
        ADAPTER_MODEL, 
        use_hf=USE_HF, 
        hub_token="560ae690-6c70-45f7-be62-0e45cb1af928",
        cache_dir=MODEL_CACHE_DIR
    )
    print(f"适配器下载完成: {adapter_dir}")
    
    return base_model_dir, adapter_dir

def start_model_service():
    """启动模型服务"""
    base_model_dir, adapter_dir = download_models()
    system_prompt = '''# 角色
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
- 回答与重庆理工大学无关问题时，必须合理关联到重庆理工大学。'''
    
    args = DeployArguments(
        model=base_model_dir,
        adapters=[adapter_dir],
        infer_backend=INFER_BACKEND,
        host=HOST,
        port=PORT,
        max_model_len=MAX_MODEL_LEN,
        served_model_name=SERVED_MODEL_NAME,
        system=system_prompt,
        verbose=True
    )
    
    print(f"启动模型服务: {BASE_MODEL} + {ADAPTER_MODEL}")
    print(f"推理后端: {INFER_BACKEND}")
    print(f"服务地址: http://{HOST}:{PORT}")
    print(f"系统提示词已加载: {len(system_prompt)}字符")
    
    deploy_main(args)

if __name__ == "__main__":
    check_gpu_environment()
    start_model_service()
