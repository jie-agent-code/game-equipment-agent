from typing import Any, Dict

from agents.base_agent import BaseAgent
from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from tools.equipment_tools import calculate_equipment_price
from tools.market_tools import query_market_trend
from tools.search_tools import search_equipment_info


PRICE_TOOLS_SCHEMA = [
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
    {
        "type": "function",
        "function": {
            "name": "calculate_equipment_price",
            "description": "根据装备属性计算基础价格，支持英雄联盟和王者荣耀",
            "parameters": {
                "type": "object",
                "properties": {
                    "game": {"type": "string", "description": "游戏名称，如 lol 或 hok"},
                    "name": {"type": "string", "description": "装备名称"},
                    "quality": {"type": "string", "description": "品质：普通/稀有/史诗/传说"},
                    "level": {"type": "integer", "description": "装备等级"},
                    "category": {"type": "string", "description": "装备类别"},
                    "attributes": {
                        "type": "array",
                        "description": "属性列表",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "value": {"type": "string"},
                            },
                        },
                    },
                    "description": {"type": "string", "description": "额外描述"},
                },
                "required": ["game", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_market_trend",
            "description": "查询指定游戏装备的市场趋势",
            "parameters": {
                "type": "object",
                "properties": {
                    "game": {"type": "string", "description": "游戏名称，如 lol 或 hok"},
                    "equipment_name": {"type": "string", "description": "装备名称，可选"},
                },
                "required": ["game"],
            },
        },
    },
]


class PriceEvaluator(BaseAgent):
    def __init__(
        self,
        llm_client: LLMClient,
        short_term_memory: ShortTermMemory,
    ):
        super().__init__(llm_client, short_term_memory)
        self.name = "价格评估师"
        prompt_lines = [
            "你是价格评估师，专精于游戏装备的价格估算。",
            "你的职责包括：",
            "1. 主动调用 search_equipment_info 工具获取装备信息。该工具会优先从官方数据源（Riot Data Dragon / 腾讯官方接口 / 内置数据库）查询，只有官方数据缺失时才回退到网络搜索；",
            "2. 调用 calculate_equipment_price 工具基于属性计算基础价格作为验证；",
            "3. 调用 query_market_trend 工具了解市场供需状况；",
            "4. 综合官方数据、公式计算和市场趋势，给出最终价格评估区间；",
            "5. 最后询问用户：'以上评估结果是否确认？如需调整请告诉我。'",
            "当前支持游戏：英雄联盟（LOL）、王者荣耀。",
            "注意：王者荣耀装备为游戏内固定金币价格，评估时直接给出官方售价即可。",
        ]
        self.system_prompt = "\n".join(prompt_lines)
        self.tools = PRICE_TOOLS_SCHEMA
        self.tool_map = {
            "search_equipment_info": search_equipment_info,
            "calculate_equipment_price": calculate_equipment_price,
            "query_market_trend": query_market_trend,
        }
