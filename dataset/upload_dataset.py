#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# =============================================================================
# 配置选项 - 请在此处修改您的配置
# =============================================================================

# 数据集配置
DATASET_NAME = "campus"           # 数据集名称
NAMESPACE = "igiugo"                 # 命名空间（用户名或组织名）
DATASET_DESCRIPTION = "数据集描述"           # 数据集描述
CHINESE_NAME = "数据集中文名"                # 中文名称（可选）

# 文件配置
JSONL_FILE_PATH = "format.jsonl"            # 要上传的jsonl文件路径
PATH_IN_REPO = "format.jsonl"               # 在仓库中的路径

# ModelScope配置
MODELSCOPE_API_TOKEN = "560ae690-6c70-45f7-be62-0e45cb1af928"                  # API Token，设置为None则使用环境变量MODELSCOPE_API_TOKEN
ENDPOINT = "https://www.modelscope.cn"       # ModelScope端点

# 上传配置
VISIBILITY_PUBLIC = 5                        # 公开可见性
VISIBILITY_PRIVATE = 1                       # 私有可见性
DATASET_VISIBILITY = VISIBILITY_PUBLIC       # 数据集可见性
LICENSE = "apache-2.0"                       # 许可证
COMMIT_MESSAGE = "上传format.jsonl数据文件"  # 提交信息

# =============================================================================
# 核心上传代码
# =============================================================================

import os
import sys
from pathlib import Path

# 添加ModelScope路径
sys.path.append(str(Path(__file__).parent.parent / "modelscope"))

from modelscope.hub.api import HubApi


def upload_jsonl_dataset():
    """上传JSONL数据集到ModelScope"""
    
    # 初始化HubApi
    hub_api = HubApi(endpoint=ENDPOINT)
    
    # 登录
    print("正在登录ModelScope...")
    try:
        hub_api.login(access_token=MODELSCOPE_API_TOKEN)
        print("登录成功")
    except Exception as e:
        print(f"登录失败: {e}")
        return False
    
    # 检查文件是否存在
    if not os.path.exists(JSONL_FILE_PATH):
        print(f"错误: 文件 {JSONL_FILE_PATH} 不存在")
        return False
    
    # 构建仓库ID
    repo_id = f"{NAMESPACE}/{DATASET_NAME}"
    
    try:
        # 上传文件
        print(f"正在上传文件 {JSONL_FILE_PATH}...")
        commit_info = hub_api.upload_file(
            path_or_fileobj=JSONL_FILE_PATH,
            path_in_repo=PATH_IN_REPO,
            repo_id=repo_id,
            repo_type="dataset",
            commit_message=COMMIT_MESSAGE
        )
        
        print(f"文件上传成功!")
        print(f"数据集地址: {ENDPOINT}/datasets/{repo_id}")
        return True
        
    except Exception as e:
        print(f"文件上传失败: {e}")
        return False


if __name__ == "__main__":
    # 检查配置
    if DATASET_NAME == "your-dataset-name" or NAMESPACE == "your-namespace":
        print("请先在文件开头配置DATASET_NAME和NAMESPACE")
        sys.exit(1)
    
    # 执行上传
    success = upload_jsonl_dataset()
    
    if success:
        print("上传完成!")
    else:
        print("上传失败!")
        sys.exit(1)
