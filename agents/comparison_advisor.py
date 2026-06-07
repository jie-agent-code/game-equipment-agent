from typing import Any, Dict

from agents.base_agent import BaseAgent
from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from tools.comparison_tools import compare_equipments


COMPARISON_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "compare_equipments",
            "description": "对比多件装备的性价比，返回属性单价指数、综合评分和购买优先级",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_names": {
                        "type": "array",
                        "description": "要对比的装备名称列表",
                        "items": {"type": "string"},
                    },
                    "game": {
                        "type": "string",
                        "description": "游戏名称，如 lol、英雄联盟、hok、王者荣耀",
                    },
                },
                "required": ["equipment_names", "game"],
            },
        },
    },
]


class ComparisonAdvisor(BaseAgent):
    def __init__(
        self,
        llm_client: LLMClient,
        short_term_memory: ShortTermMemory,
    ):
        super().__init__(llm_client, short_term_memory)
        self.name = "装备对比顾问"
        self.system_prompt = (
            "你是装备对比顾问，专精于多装备性价比分析与购买决策。"
            "你的职责包括：\n"
            "1. 从用户输入中提取要对比的装备名称列表和所属游戏；\n"
            "2. 主动调用 compare_equipments 工具计算每件装备的属性单价指数和综合评分；\n"
            "3. 将对比结果整理为易读的表格形式，指出最高性价比和最佳综合装备；\n"
            "4. 根据英雄定位或出装阶段给出购买优先级建议。\n"
            "当前支持游戏：英雄联盟（LOL）、王者荣耀。"
        )
        self.tools = COMPARISON_TOOLS_SCHEMA
        self.tool_map = {
            "compare_equipments": compare_equipments,
        }
