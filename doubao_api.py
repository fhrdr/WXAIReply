from volcenginesdkarkruntime import Ark
import json
import base64


class DoubaoAPI:
    def __init__(self, api_key, base_url, model, system_prompt=None):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = None
        self.system_prompt = system_prompt or """你是一个专业的客服助手，能够快速生成专业、礼貌、简洁的回复话术。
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

    def init_client(self):
        if self.client is not None:
            return True
        if not self.api_key:
            return False
        try:
            self.client = Ark(
                base_url=self.base_url,
                api_key=self.api_key
            )
            return True
        except Exception as e:
            print(f"初始化客户端失败: {e}")
            return False

    def analyze_image(self, image_data, prompt=None):
        if not self.api_key:
            return {"error": "请先在设置中配置API Key"}

        if not self.init_client():
            return {"error": "初始化API客户端失败"}

        if prompt is None:
            prompt = """你是一个专业的客服助手，能够快速生成专业、礼貌、简洁的回复话术。
请分析这张企业微信聊天截图，识别出最新的收到的消息内容（对方发送的消息），然后根据用户的消息，生成5条不同的回复建议，每条回复都要：
1. 专业且礼貌
2. 简洁明了
3. 针对性强
4. 适合企业微信沟通场景
请以JSON格式返回，格式如下：
{
    "message": "识别到的对方发送的最新消息内容",
    "responses": [
        {"style": "正式", "content": "回复内容"},
        {"style": "亲切", "content": "回复内容"},
        {"style": "简洁", "content": "回复内容"}
    ]
}

注意：
1. message字段是对方发送的最新消息，不是自己发送的
2. responses字段包含5条不同风格的回复建议
3. 每条回复要专业、礼貌、简洁"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{image_data}"}
                            }
                        ]
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )

            if response and hasattr(response, 'choices') and len(response.choices) > 0:
                content = response.choices[0].message.content
                return self.parse_image_response(content)
            else:
                return {"error": "API返回数据格式错误"}

        except Exception as e:
            return {"error": f"图片分析失败: {str(e)}"}

    def parse_image_response(self, content):
        try:
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
                if "message" not in data:
                    data["message"] = ""
                if "responses" not in data:
                    data["responses"] = []
                return data
            else:
                return {"message": content, "responses": []}
        except json.JSONDecodeError:
            return {"message": content, "responses": []}

    def generate_response(self, message, context=None):
        if not self.api_key:
            return {"error": "请先在设置中配置API Key"}

        if not self.init_client():
            return {"error": "初始化API客户端失败"}

        messages = [
            {"role": "system", "content": self.system_prompt}
        ]

        if context:
            messages.append({"role": "user", "content": f"上下文：{context}\n\n当前消息：{message}"})
        else:
            messages.append({"role": "user", "content": message})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=2000,
                thinking={"type": "disabled"}
            )

            if response and hasattr(response, 'choices') and len(response.choices) > 0:
                content = response.choices[0].message.content
                return self.parse_response(content)
            else:
                return {"error": "API返回数据格式错误"}

        except Exception as e:
            return {"error": f"请求失败: {str(e)}"}

    def parse_response(self, content):
        try:
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
                return data
            else:
                return {"responses": [{"style": "默认", "content": content}]}
        except json.JSONDecodeError:
            return {"responses": [{"style": "默认", "content": content}]}
