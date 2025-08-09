# Coze SDK 代理池轮询功能使用指南

## 概述

Coze Python SDK 完全支持代理池轮询功能，可以有效提高并发处理能力，避免单IP限制，在多Bot并发场景下特别有用。

## 功能特性

### ✅ 完整的代理支持
- **HTTP/HTTPS代理**: 支持标准HTTP代理协议
- **SOCKS代理**: 支持SOCKS4/SOCKS5代理
- **代理认证**: 支持用户名密码认证
- **环境变量**: 支持标准代理环境变量

### ✅ 代理池轮询
- **轮询模式**: 按顺序轮换使用代理
- **随机模式**: 随机选择代理服务器
- **连接池管理**: 每个代理独立的连接池
- **智能重试**: 代理失败自动重试

### ✅ 多Bot + 代理池
- **双层并发**: Bot级并发 + 代理级并发
- **负载均衡**: 智能分配请求到不同代理
- **故障转移**: 代理故障自动切换
- **性能监控**: 实时监控代理使用情况

## 配置方式

### 1. 基本配置

在 `muti_bot_coze.py` 顶部配置区域设置：

```python
# 代理池配置
ENABLE_PROXY_POOL = True                 # 启用代理池轮询
PROXY_POOL = [                          # 代理服务器列表
    "http://proxy1.example.com:8080",
    "http://proxy2.example.com:8080", 
    "http://proxy3.example.com:8080",
    "socks5://proxy4.example.com:1080",
]
PROXY_POOL_MODE = "round_robin"         # 轮询模式
PROXY_TIMEOUT = 30                      # 超时时间（秒）
PROXY_RETRY_TIMES = 2                   # 重试次数
```

### 2. 代理认证

如果代理需要认证，在URL中包含用户名密码：

```python
PROXY_POOL = [
    "http://username:password@proxy1.example.com:8080",
    "http://user2:pass2@proxy2.example.com:8080",
    "socks5://user:pass@proxy3.example.com:1080",
]
```

### 3. 混合配置

```python
PROXY_POOL = [
    "http://free-proxy.example.com:8080",         # 免费代理
    "http://user:pass@auth-proxy.example.com:8080", # 认证代理
    "socks5://socks-proxy.example.com:1080",      # SOCKS代理
]
```

## 使用示例

### 示例1: 基本代理池轮询

```python
# 配置
ENABLE_PROXY_POOL = True
PROXY_POOL = [
    "http://proxy1.example.com:8080",
    "http://proxy2.example.com:8080", 
    "http://proxy3.example.com:8080",
]
PROXY_POOL_MODE = "round_robin"

# 运行
python muti_bot_coze.py
```

输出示例：
```
🔗 使用代理: http://proxy1.example.com:8080
🔗 使用代理: http://proxy2.example.com:8080
🔗 使用代理: http://proxy3.example.com:8080
Bot 86387 🔗 (代理池) 开始处理 10 个问题...
```

### 示例2: 随机代理选择

```python
ENABLE_PROXY_POOL = True
PROXY_POOL = [
    "http://proxy1.example.com:8080",
    "http://proxy2.example.com:8080", 
    "http://proxy3.example.com:8080",
]
PROXY_POOL_MODE = "random"  # 随机选择
```

### 示例3: 故障转移和重试

```python
ENABLE_PROXY_POOL = True
PROXY_POOL = [
    "http://good-proxy.example.com:8080",
    "http://backup-proxy.example.com:8080",
]
PROXY_RETRY_TIMES = 3  # 失败后重试3次
```

输出示例：
```
🔄 代理错误重试 1/3: Connection timeout
🔗 使用代理: http://backup-proxy.example.com:8080
✓ 问题 1 [Bot:86387]: 什么是人工智能... (2.34s)
```

## 高级配置

### 1. 代理池 + 多Bot配置

```python
# 代理池配置
ENABLE_PROXY_POOL = True
PROXY_POOL = [
    "http://proxy1.example.com:8080",
    "http://proxy2.example.com:8080", 
    "http://proxy3.example.com:8080",
    "http://proxy4.example.com:8080",
]

# 多Bot配置
MULTI_BOT_MODE = "auto"
MAX_BOTS_TO_USE = 4
TASK_DISTRIBUTION = "round_robin"

# 并发配置
MAX_CONCURRENT_PER_BOT = 10    # 每个Bot 10个并发
BOT_MAX_CONCURRENT = 4         # 4个Bot同时工作
```

这种配置下的并发效果：
- 4个Bot × 10个并发 = 40个同时进行的请求
- 4个代理轮流处理请求，每个代理平均承担10个并发
- 总体可达到极高的处理速度

### 2. 环境变量配置

如果不想在代码中硬编码代理，可以使用环境变量：

```bash
# Linux/Mac
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
export ALL_PROXY=socks5://proxy.example.com:1080

# Windows
set HTTP_PROXY=http://proxy.example.com:8080
set HTTPS_PROXY=http://proxy.example.com:8080
```

然后设置：
```python
ENABLE_PROXY_POOL = False  # 使用环境变量而不是代理池
```

## 性能优化建议

### 1. 代理数量选择
- **轻量级任务**: 2-4个代理足够
- **中等负载**: 5-10个代理
- **高强度任务**: 10-20个代理

### 2. 超时配置
```python
PROXY_TIMEOUT = 30      # 代理超时
MAX_POLL_ATTEMPTS = 30  # 轮询次数
POLL_INTERVAL = 1       # 轮询间隔
```

### 3. 并发配置
```python
# 保守配置（稳定优先）
MAX_CONCURRENT_PER_BOT = 5
BOT_MAX_CONCURRENT = 2

# 激进配置（速度优先）
MAX_CONCURRENT_PER_BOT = 20
BOT_MAX_CONCURRENT = 8
```

## 监控和调试

### 1. 实时监控
程序运行时会显示代理使用情况：

```
🔗 使用代理: http://proxy1.example.com:8080
🔗 使用代理: http://proxy2.example.com:8080
Bot 86387 🔗 (代理池) 开始处理 15 个问题...
Bot 86388 🔗 (代理池) 开始处理 15 个问题...
🔄 代理错误重试 1/2: proxy connection failed
✓ 问题 1 [Bot:86387]: 什么是AI... (1.23s)
✓ 问题 2 [Bot:86388]: 机器学习... (0.95s)
```

### 2. 统计信息
完成后会显示详细统计：

```
==================================================
处理完成统计
==================================================
总耗时: 45.67秒
成功处理: 98/100 (98.0%)
失败数量: 2
平均每题耗时: 0.46秒

各Bot性能统计:
  Bot 86387: 24/25 (96.0%) 平均: 0.48s
  Bot 86388: 25/25 (100.0%) 平均: 0.44s
  Bot 86389: 24/25 (96.0%) 平均: 0.47s
  Bot 86390: 25/25 (100.0%) 平均: 0.45s
```

## 故障排除

### 1. 常见问题

**代理连接失败**
```
🔄 代理错误重试 1/2: proxy connection failed
```
- 检查代理服务器是否正常
- 验证代理地址和端口
- 确认网络连接

**认证失败**
```
🔄 代理错误重试 1/2: proxy authentication required
```
- 检查用户名密码是否正确
- 确认代理URL格式: `http://user:pass@proxy:port`

**超时错误**
```
🔄 代理错误重试 1/2: proxy timeout
```
- 增加 `PROXY_TIMEOUT` 值
- 检查代理服务器响应速度
- 考虑更换更快的代理

### 2. 调试模式

启用调试模式查看详细信息：
```python
DEBUG = True
```

## 最佳实践

### 1. 代理质量
- 使用稳定的付费代理服务
- 定期测试代理可用性
- 避免使用过慢的免费代理

### 2. 并发控制
- 根据代理承载能力调整并发数
- 监控代理服务器负载
- 避免过度请求导致封禁

### 3. 容错设计
- 设置合理的重试次数
- 准备备用代理列表
- 实现优雅降级（代理失败时使用直连）

### 4. 性能监控
- 记录各代理的成功率
- 监控平均响应时间
- 定期清理失效代理

## 完整配置示例

```python
# 生产环境推荐配置
ENABLE_PROXY_POOL = True
PROXY_POOL = [
    "http://user1:pass1@premium-proxy1.example.com:8080",
    "http://user2:pass2@premium-proxy2.example.com:8080", 
    "http://user3:pass3@premium-proxy3.example.com:8080",
    "http://user4:pass4@premium-proxy4.example.com:8080",
]
PROXY_POOL_MODE = "round_robin"
PROXY_TIMEOUT = 30
PROXY_RETRY_TIMES = 2

# 多Bot配置
MULTI_BOT_MODE = "auto"
MAX_BOTS_TO_USE = 4
TASK_DISTRIBUTION = "round_robin"

# 并发配置
MAX_CONCURRENT_PER_BOT = 10
BOT_MAX_CONCURRENT = 4
MAX_POLL_ATTEMPTS = 30
POLL_INTERVAL = 1
```

通过这种配置，可以实现：
- 4个Bot同时工作
- 每个Bot 10个并发请求
- 4个代理轮流处理40个并发请求
- 高容错性和高性能的并发处理

## 总结

Coze SDK的代理池轮询功能提供了：

✅ **完整的代理支持**: HTTP/HTTPS/SOCKS代理全支持  
✅ **智能轮询**: 多种代理选择策略  
✅ **故障转移**: 自动重试和切换  
✅ **性能优化**: 连接池管理和并发控制  
✅ **易于配置**: 简单配置即可启用  
✅ **生产就绪**: 稳定可靠的企业级方案  

通过合理配置代理池，可以显著提升Coze API的调用性能和稳定性。 