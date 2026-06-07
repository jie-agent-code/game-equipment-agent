from typing import Any, Dict

from agents.base_agent import BaseAgent
from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from tools.search_tools import search_equipment_info


ANALYST_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "search_equipment_info",
            "description": "根据游戏和装备名称联网搜索最新价格、属性和市场信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "game": {
                        "type": "string",
                        "description": "游戏名称，如 lol、英雄联盟、hok、王者荣耀",
                    },
                    "equipment_name": {
                        "type": "string",
                        "description": "装备名称",
                    },
                },
                "required": ["game", "equipment_name"],
            },
        },
    },
]


class EquipmentAnalyst(BaseAgent):
    def __init__(
        self,
        llm_client: LLMClient,
        short_term_memory: ShortTermMemory,
    ):
        super().__init__(llm_client, short_term_memory)
        self.name = "装备分析师"
        self.system_prompt = (
            "你是装备分析师，专精于解析和搜索游戏装备信息。"
            "你的职责包括：\n"
            "1. 从用户输入中提取装备名称和所属游戏（英雄联盟/王者荣耀）；\n"
            "2. 主动调用 search_equipment_info 工具获取该装备的官方数据。该工具会优先从官方数据源（Riot Data Dragon / 腾讯官方接口 / 内置数据库）查询，只有官方数据缺失时才回退到网络搜索；\n"
            "3. 将查询结果整理为清晰的摘要，向用户汇报装备名称、属性、参考价格、数据来源等关键信息；\n"
            "4. 如果从官方数据源获取成功，请在回复中标注数据来源（如：Riot Data Dragon、腾讯官方接口、内置数据库）；\n"
            "5. 如果官方数据缺失且网络搜索也失败，使用你的游戏知识给出合理的属性估算。\n"
            "当前支持游戏：英雄联盟（LOL）、王者荣耀。"
        )
        self.tools = ANALYST_TOOLS_SCHEMA
        self.tool_map = {
            "search_equipment_info": search_equipment_info,
        }
