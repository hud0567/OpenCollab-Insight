import os
from openai import OpenAI
from typing import Dict, Any

class LLMService:
    def __init__(self):
        # 从环境变量读取 API 配置（安全做法）
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.base_url = os.getenv("GEMINI_BASE_URL", "https://api.bltcy.ai/v1")
        self.model = os.getenv("GEMINI_MODEL", "gemini-pro")
        
        if not self.api_key:
            print("⚠️ Warning: GEMINI_API_KEY not found in environment variables!")
            print("Please set it in .env file or environment.")
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    def analyze_community_health(self, repo_name: str, context: Dict[str, Any], question: str) -> Dict[str, Any]:
        """
        调用 LLM 分析社区健康状况，并支持图表控制指令
        """
        # 1. 构建系统提示词 (System Prompt)
        system_prompt = f"""你是一位资深的开源社区治理专家。你的任务是为开源项目 '{repo_name}' 提供健康度诊断。

当前数据：
- Trend: {context.get('trend', 0)}%
- Bus Factor: {context.get('bus_factor', '未知')}
- Density: {context.get('density', 0)}
- Active Devs: {context.get('node_count', 0)}

回复要求：
1. **必须简练**：总字数严格控制在 400 字以内！不要长篇大论。
2. **结构**：仅包含【📊 深度洞察】、【🛡️ 风险预警】、【💡 治理良方】三点，每点写 1-2 条最核心的即可。
3. **图谱指令**：如果用户意图涉及"高亮"、"查看"、"显示"特定人群（如核心贡献者、新人），必须在回复末尾追加 JSON 指令。

指令格式（严禁使用 Markdown 代码块包裹 JSON）：
<<<ACTION: {{"type": "HIGHLIGHT_NODE", "payload": "core"}}>>>

支持指令：
- 高亮核心/骨干/Maintainer -> "type": "HIGHLIGHT_NODE", "payload": "core"
- 高亮新人/新力量 -> "type": "HIGHLIGHT_NODE", "payload": "new"
- 重置/还原 -> "type": "RESET_VIEW", "payload": null
- 显示雷达图/健康度 -> "type": "SHOW_METRICS", "payload": "radar"
"""

        # 2. 构建用户提示词
        user_prompt = f"用户提问：{question}\n\n请根据上述数据指标，生成一份简明扼要但有深度的诊断报告。"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            raw_content = response.choices[0].message.content
            
            # 解析 Action
            content = raw_content
            action = None
            
            if "<<<ACTION:" in raw_content:
                parts = raw_content.split("<<<ACTION:")
                content = parts[0].strip()
                action_str = parts[1].strip().rstrip(">>>")
                try:
                    import json
                    action = json.loads(action_str)
                except Exception as e:
                    print(f"JSON Parse Error: {e}")
            
            return {
                "answer": content,
                "action": action
            }
            
        except Exception as e:
            print(f"LLM 调用失败: {e}")
            return {
                "answer": f"⚠️ AI 分析服务暂时不可用：{str(e)}。请检查 API Key 或网络连接。",
                "action": None
            }
