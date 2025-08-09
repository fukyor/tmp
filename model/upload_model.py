#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from modelscope.hub.api import HubApi

# 核心配置
DEFAULT_COMMIT_MESSAGE = "Upload model to ModelScope Hub"
MODEL_ID = "igiugo/campus"
# 检查点路径 - 训练后的模型文件夹
MODEL_FOLDER_PATH = "../train/output/v0-20250608-112237/checkpoint-45"
ACCESS_TOKEN = "560ae690-6c70-45f7-be62-0e45cb1af928" 

def upload_model_folder(
    model_id: str,
    model_folder_path: str,
    access_token: str = None,
    commit_message: str = None
):
    """
    上传模型文件夹到ModelScope Hub
    
    Args:
        model_id (str): 模型ID，格式为 'namespace/model_name'
        model_folder_path (str): 本地模型文件夹路径
        access_token (str): 访问令牌，如果为None则从环境变量获取
        commit_message (str): 提交信息
    
    Returns:
        CommitInfo: 提交信息对象
    """
    
    # 初始化HubApi
    api = HubApi()
    
    # 登录
    if access_token:
        api.login(access_token=access_token)
    else:
        api.login()
    
    # 设置默认提交信息
    if not commit_message:
        commit_message = DEFAULT_COMMIT_MESSAGE
    
    try:
        print(f"开始上传模型文件夹: {model_folder_path}")
        print(f"目标模型ID: {model_id}")
        
        # 使用官方upload_folder方法
        commit_info = api.upload_folder(
            repo_id=model_id,
            folder_path=model_folder_path,
            repo_type="model",
            commit_message=commit_message,
            token=access_token
        )
        
        print(f"模型上传成功!")
        print(f"提交信息: {commit_info.commit_message}")
        return commit_info
        
    except Exception as e:
        print(f"上传失败: {str(e)}")
        raise

def upload_files(
    model_id: str,
    file_paths: list,
    access_token: str = None,
    commit_message: str = None
):
    """
    上传文件列表到ModelScope Hub
    
    Args:
        model_id (str): 模型ID
        file_paths (list): 文件路径列表
        access_token (str): 访问令牌
        commit_message (str): 提交信息
    
    Returns:
        CommitInfo: 提交信息对象
    """
    
    api = HubApi()
    
    if access_token:
        api.login(access_token=access_token)
    else:
        api.login()
    
    if not commit_message:
        commit_message = f"Upload files to {model_id}"
    
    commit_info = api.upload_folder(
        repo_id=model_id,
        folder_path=file_paths,
        repo_type="model",
        commit_message=commit_message,
        token=access_token
    )
    
    return commit_info

if __name__ == "__main__":

    upload_model_folder(
        model_id=MODEL_ID,
        model_folder_path=MODEL_FOLDER_PATH,
        access_token=ACCESS_TOKEN
    )
    
    print("ModelScope模型上传工具")
    print("使用前请设置MODELSCOPE_API_TOKEN环境变量")
