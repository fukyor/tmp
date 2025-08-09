# ModelScope-Agent Windows本地部署 + Go后端集成方案

## 一、整体架构设计

```
Windows服务器
├── Python模型服务层 (model.py)
│   ├── ModelScope-Agent本地部署
│   ├── Swift/PyTorch推理引擎
│   └── OpenAI兼容API接口 (http://localhost:8000/v1/*)
│
├── Go后端服务层 (待实现)
│   ├── HTTP客户端调用模型API
│   ├── 业务逻辑处理
│   ├── 数据库操作
│   └── 前端API接口
│
└── 前端应用层
    └── 调用Go API获取模型回答
```

## 二、Python模型服务设计 (model.py)

### 2.1 核心功能
- 自动从ModelScope下载指定模型
- 基于MS-Swift框架部署ModelScope-Agent
- 提供OpenAI兼容的REST API接口
- 支持多种大语言模型和工具调用

### 2.2 配置参数设计
```python
# ========== 可配置参数 ==========
BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"  # 基础模型ID
ADAPTER_MODEL = "igiugo/campus"  # 微调适配器ID(可选)
MODEL_CACHE_DIR = "C:/Users/Administrator/.cache/modelscope/hub/models"  # 自定义下载路径
INFER_BACKEND = "pt"  # pt/lmdeploy
HOST = "0.0.0.0"
PORT = 8000
MAX_MODEL_LEN = 8192
SERVED_MODEL_NAME = "igiugo/campus"
USE_HF = False  # 使用ModelScope下载(False)或HuggingFace下载(True)
```

### 2.3 服务启动流程
1. 检测GPU环境
2. 创建指定的模型下载目录
3. 从ModelScope下载基础模型和微调适配器到指定路径
4. 初始化MS-Swift部署配置(基础模型+适配器)
5. 启动PyTorch推理引擎
6. 创建OpenAI兼容API服务器

## 三、Go后端服务设计

### 3.1 核心组件
```go
// HTTP客户端模块
type ModelClient struct {
    BaseURL string
    APIKey  string
    Client  *http.Client
}

// 请求/响应结构体
type ChatRequest struct {
    Model       string      `json:"model"`
    Messages    []Message   `json:"messages"`
    Temperature float64     `json:"temperature"`
    MaxTokens   int         `json:"max_tokens"`
}

type ChatResponse struct {
    ID      string   `json:"id"`
    Object  string   `json:"object"`
    Choices []Choice `json:"choices"`
}
```

### 3.2 API接口设计
```go
// 直接调用模型接口
POST /api/v1/chat/completions
{
    "prompt": "用户输入",
    "system_prompt": "系统提示词",
    "temperature": 0.7
}

// 返回结果
{
    "success": true,
    "data": {
        "response": "模型回答内容",
        "tokens_used": 256
    }
}
```

### 3.3 业务逻辑层
1. **请求预处理**: 输入验证、提示词组装
2. **模型调用**: HTTP客户端调用Python模型服务
3. **响应后处理**: 结果解析、格式化、存储
4. **错误处理**: 模型服务异常、网络异常处理

## 四、技术实现要点

### 4.1 Python模型服务 (model.py)
- 使用Swift框架的deploy命令启动服务
- 基于FastAPI提供OpenAI兼容接口
- 支持流式输出和非流式输出
- 内置健康检查端点

### 4.2 Go后端集成
- 使用标准库net/http作为HTTP客户端
- 实现连接池和重试机制
- 异步调用和超时控制
- 结构化日志记录

### 4.3 部署架构
```
启动顺序:
1. 执行 python model.py 启动模型服务
2. 等待模型服务就绪 (健康检查)
3. 启动Go后端服务
4. Go服务通过HTTP调用模型API
```

## 五、接口规范设计

### 5.1 Python服务API (OpenAI兼容)
```bash
# 模型列表
GET http://localhost:8000/v1/models

# 聊天补全
POST http://localhost:8000/v1/chat/completions
Content-Type: application/json
{
    "model": "Qwen2.5-7B-Instruct",
    "messages": [
        {"role": "user", "content": "你好"}
    ]
}
```

### 5.2 Go服务调用示例
```go
func CallModel(prompt string) (string, error) {
    client := &http.Client{Timeout: 30 * time.Second}
    
    request := ChatRequest{
        Model: "Qwen2.5-7B-Instruct",
        Messages: []Message{
            {Role: "user", Content: prompt},
        },
    }
    
    // 调用Python模型服务
    resp, err := client.Post("http://localhost:8000/v1/chat/completions", ...)
    
    // 解析响应并返回结果
    return parseResponse(resp)
}
```

## 六、性能优化策略

### 6.1 模型服务优化
- 使用PyTorch原生推理引擎
- 启用GPU加速 (CUDA环境)
- 模型预加载避免冷启动
- 合理设置batch_size和max_length

### 6.2 Go服务优化
- HTTP连接池复用
- 请求批处理 (可选)
- 结果缓存 (相同输入)
- 异步处理长时间推理

## 七、错误处理和监控

### 7.1 异常情况
- 模型服务未启动或崩溃
- GPU内存不足
- 网络连接超时
- 输入格式错误

### 7.2 监控指标
- 模型服务响应时间
- 请求成功率
- GPU利用率
- 内存使用情况

## 八、部署清单

### 8.1 Python环境依赖
```bash
pip install ms-swift[llm]
pip install modelscope-agent
```

### 8.2 Go环境依赖
```bash
go mod init model-backend
go get github.com/gin-gonic/gin  # Web框架
go get github.com/sirupsen/logrus  # 日志库
```

### 8.3 启动方式
```bash
# 直接启动Python模型服务
python model.py

# 另开终端启动Go后端服务
go run main.go
```

## 九、支持的模型示例

### 9.1 常用ModelScope模型ID
```python
# 通义千问系列
"Qwen/Qwen2.5-7B-Instruct"
"Qwen/Qwen2.5-14B-Instruct" 
"Qwen/Qwen2.5-32B-Instruct"

# 百川系列
"baichuan-inc/Baichuan2-7B-Chat"
"baichuan-inc/Baichuan2-13B-Chat"

# ChatGLM系列
"ZhipuAI/chatglm3-6b"
"ZhipuAI/glm-4-9b-chat"

# 其他模型
"01ai/Yi-1.5-9B-Chat"
"THUDM/codegeex4-all-9b"
```

### 9.2 模型切换方法

#### 使用完整模型:
```python
BASE_MODEL = "ZhipuAI/chatglm3-6b"  # 切换到ChatGLM
ADAPTER_MODEL = None  # 不使用适配器
```

#### 使用微调适配器:
```python
BASE_MODEL = "Qwen/Qwen2.5-7B-Instruct"  # 基础模型
ADAPTER_MODEL = "your_username/your_adapter"  # 您的微调适配器
```

### 9.3 自定义下载路径
您可以指定模型下载到任意路径：
```python
# Windows路径示例
MODEL_CACHE_DIR = "D:/Models/cache"
MODEL_CACHE_DIR = "C:/MyModels"

# Linux路径示例  
MODEL_CACHE_DIR = "/home/user/models"
MODEL_CACHE_DIR = "/data/models"
```

## 十、方案优势

1. **自动下载**: 支持从ModelScope自动拉取指定模型
2. **简洁高效**: PyTorch原生推理引擎，依赖最少
3. **标准化**: OpenAI兼容接口便于集成
4. **可扩展**: 支持多模型、多工具调用
5. **解耦合**: Python专注模型推理，Go专注业务逻辑
6. **易维护**: 模块化设计，各层职责清晰

此方案严格遵循官方文档和SDK，确保稳定性和兼容性。