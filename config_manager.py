import json
import os
from pathlib import Path


class ConfigManager:
    def __init__(self, config_path="config.json"):
        self.config_path = Path(config_path)
        self.config = self.load_config()

    def load_config(self):
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                return self.get_default_config()
        else:
            config = self.get_default_config()
            self.save_config(config)
            return config

    def get_default_config(self):
        return {
            "api_key": "",
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "model": "ep-20250105174951-x9j4k",
            "window_title": "企业微信",
            "click_action": "copy",
            "dock_position": "right",
            "system_prompt": """你是一个专业的客服助手，能够快速生成专业、礼貌、简洁的回复话术。
请根据用户的消息，生成5条不同的回复建议，每条回复都要：
1. 专业且礼貌
2. 简洁明了
3. 针对性强
4. 适合企业微信沟通场景

请以JSON格式返回，格式如下：
{
    "responses": [
        {"style": "正式", "content": "回复内容"},
        {"style": "亲切", "content": "回复内容"},
        {"style": "简洁", "content": "回复内容"}
    ]
}"""
        }

    def save_config(self, config=None):
        if config is None:
            config = self.config
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            self.config = config
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self.save_config()

    def get_all(self):
        return self.config.copy()
