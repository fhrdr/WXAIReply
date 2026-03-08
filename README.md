# 企业微信智能助手

基于 PySide6 和豆包 API 的企业微信智能回复助手。

## 功能特性

1. **窗口吸附** - 自动吸附到企业微信窗口左侧或右侧，高度同步
2. **截图识别** - 对企业微信窗口截图，通过豆包 API 智能识别消息内容
3. **智能回复** - 通过豆包 API 快速生成专业、礼貌的回复话术
4. **多种输入方式** - 支持手动输入、截图识别、粘贴剪贴板内容
5. **一键发送** - 点击话术即可自动切换到企业微信窗口粘贴发送
6. **配置管理** - 支持自定义 API Key、模型、吸附位置等设置
7. **任务栏显示** - 程序显示在 Windows 任务栏中，方便切换

##  页面展示

![image-20260308133933276](./README.assets/image-20260308133933276.png)

![image-20260308133939769](./README.assets/image-20260308133939769.png)

![image-20260308133952408](./README.assets/image-20260308133952408.png)

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置说明

首次运行前，请在设置中配置豆包 API 信息，或直接编辑 `config.json` 文件：

```json
{
    "api_key": "your_api_key_here",
    "base_url": "https://ark.cn-beijing.volces.com/api/v3",
    "model": "your_model_id",
    "window_title": "企业微信",
    "click_action": "send",
    "dock_position": "right",
    "system_prompt": "..."
}
```

### 配置项说明

| 配置项 | 说明 |
|--------|------|
| api_key | 豆包 API 密钥 |
| base_url | API 基础 URL |
| model | 模型 ID |
| window_title | 企业微信窗口标题 |
| click_action | 点击动作：copy（仅复制）或 send（粘贴并发送） |
| dock_position | 吸附位置：left（左侧）或 right（右侧） |
| system_prompt | AI 生成回复的系统提示词 |

## 使用方法

1. 运行程序：`python main.py`
2. 确保企业微信已打开
3. 程序会自动吸附到企业微信窗口指定侧
4. 使用以下方式输入消息：
   - 点击「识别」按钮自动截图识别最新消息
   - 点击「粘贴」按钮从剪贴板粘贴
   - 手动在输入框中输入
5. 点击「AI生成回复话术」按钮生成回复
6. 点击任意回复卡片即可自动发送到企业微信

## 文件说明

| 文件 | 说明 |
|------|------|
| main.py | 程序入口 |
| main_window.py | 主窗口界面和核心逻辑 |
| settings_dialog.py | 设置对话框 |
| config_manager.py | 配置管理 |
| doubao_api.py | 豆包 API 调用 |
| config.json | 配置文件 |
| requirements.txt | 依赖列表 |

## 注意事项

1. 程序需要 Windows 操作系统
2. 需要确保企业微信窗口可见（未最小化）
3. 如果企业微信窗口隐藏或最小化，助手窗口会自动隐藏
4. 支持高 DPI 显示器，会自动处理 DPI 缩放

## 快捷操作

- 点击回复卡片：根据设置自动粘贴或粘贴并发送
- 拖动标题栏：临时移动窗口位置（松开后会重新吸附）
- 点击设置按钮：打开设置对话框
- 点击关闭按钮：退出程序
