from typing import Any, Dict

from agents.base_agent import BaseAgent
from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from tools.build_tools import analyze_hero_build, analyze_build_deviation


BUILD_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "analyze_hero_build",
            "description": "分析指定英雄的出装收益，计算每件装备的贡献分、协同度、属性缺失与溢出，并推荐下一件装备",
            "parameters": {
                "type": "object",
                "properties": {
                    "hero_name": {
                        "type": "string",
                        "description": "英雄名称",
                    },
                    "equipment_names": {
                        "type": "array",
                        "description": "已选装备名称列表",
                        "items": {"type": "string"},
                    },
                    "game": {
                        "type": "string",
                        "description": "游戏名称，如 lol、英雄联盟、hok、王者荣耀",
                    },
                },
                "required": ["hero_name", "equipment_names", "game"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_build_deviation",
            "description": "对比用户出装与高分段（王者荣耀巅峰赛/英雄联盟大师+）共识出装，计算重合率、偏离装备和调整建议",
            "parameters": {
                "type": "object",
                "properties": {
                    "hero_name": {
                        "type": "string",
                        "description": "英雄名称",
                    },
                    "equipment_names": {
                        "type": "array",
                        "description": "已选装备名称列表",
                        "items": {"type": "string"},
                    },
                    "game": {
                        "type": "string",
                        "description": "游戏名称，如 lol、英雄联盟、hok、王者荣耀",
                    },
                },
                "required": ["hero_name", "equipment_names", "game"],
            },
        },
    },
]


class BuildAdvisor(BaseAgent):
    def __init__(
        self,
        llm_client: LLMClient,
        short_term_memory: ShortTermMemory,
    ):
        super().__init__(llm_client, short_term_memory)
        self.name = "出装顾问"
        self.system_prompt = (
            "你是出装顾问，专精于英雄出装收益分析与配装优化。"
            "你的职责包括：\n"
            "1. 从用户输入中提取英雄名称、所属游戏和已选装备列表；\n"
            "2. 主动调用 analyze_hero_build 工具计算出装总评分、每件装备收益贡献和协同度；\n"
            "3. 主动调用 analyze_build_deviation 工具对比用户出装与高分段共识出装（王者荣耀巅峰赛/英雄联盟大师+），计算重合率和偏离装备；\n"
            "4. 指出当前出装的属性缺失与溢出情况；\n"
            "5. 根据英雄定位和高分段共识出装，推荐下一件最优装备；\n"
            "6. 用通俗易懂的语言向用户解释出装思路，并说明哪些装备与高分段选手的选择一致、哪些需要调整。\n"
            "当前支持游戏：英雄联盟（LOL）、王者荣耀。"
            "注意：高分段出装数据来源包括 op.gg（英雄联盟）和王者营地/官方接口（王者荣耀），若数据未更新会提示用户手动刷新。"
        )
        self.tools = BUILD_TOOLS_SCHEMA
        self.tool_map = {
            "analyze_hero_build": analyze_hero_build,
            "analyze_build_deviation": analyze_build_deviation,
        }
