# ModelScope 模型上传工具

基于 ModelScope 官方 API 的简洁上传工具。

## 安装

```bash
pip install modelscope
```

## 使用

### 上传文件夹
```python
from upload_model import upload_model_folder

upload_model_folder(
    model_id="namespace/model_name",
    model_folder_path="./model_folder",
    access_token="your_token"
)
```

### 上传文件列表
```python
from upload_model import upload_files

files = ["./model.bin", "./config.json"]
upload_files(
    model_id="namespace/model_name", 
    file_paths=files,
    access_token="your_token"
)
```

### 使用环境变量
```python
import os
os.environ['MODELSCOPE_API_TOKEN'] = 'your_token'

upload_model_folder(
    model_id="namespace/model_name",
    model_folder_path="./model_folder"
)
```

## 获取Token

访问 [ModelScope](https://www.modelscope.cn/my/myaccesstoken) 获取访问令牌。 