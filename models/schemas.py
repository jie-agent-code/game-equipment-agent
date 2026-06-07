from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class EquipmentAttribute(BaseModel):
    name: str
    value: str


class EquipmentInput(BaseModel):
    game: str = Field(..., description="游戏名称: lol 或 王者荣耀")
    name: str = Field(..., description="装备名称")
    quality: str = Field("普通", description="品质: 普通/稀有/史诗/传说")
    level: int = Field(1, description="装备等级/阶数")
    category: str = Field("", description="装备类别")
    attributes: List[EquipmentAttribute] = Field(default_factory=list)
    description: str = Field("", description="额外描述")


class PriceResult(BaseModel):
    base_price: float = 0.0
    market_adjusted_price: float = 0.0
    price_range_low: float = 0.0
    price_range_high: float = 0.0
    currency: str = "CNY"
    reasoning: str = ""


class MarketTrend(BaseModel):
    trend: str = "stable"
    demand_index: float = 50.0
    supply_index: float = 50.0
    avg_price: float = 0.0
    notes: str = ""


class EquipmentComparisonInput(BaseModel):
    game: str = Field(..., description="游戏名称")
    equipment_names: List[str] = Field(..., description="要对比的装备名称列表")


class ComparisonItem(BaseModel):
    name: str
    price: float
    recipe_price: float = 0.0
    category: str
    attribute_score: float
    value_index: float
    overall_score: float


class ComparisonResult(BaseModel):
    game: str
    items: List[ComparisonItem]
    best_value: str
    best_overall: str
    suggestion: str


class HeroBuildInput(BaseModel):
    game: str = Field(..., description="游戏名称")
    hero_name: str = Field(..., description="英雄名称")
    equipment_names: List[str] = Field(default_factory=list, description="已选装备列表")


class BuildEquipmentItem(BaseModel):
    name: str
    price: float
    contribution_score: float
    synergy_score: float
    notes: str


class BuildAnalysisResult(BaseModel):
    game: str
    hero_name: str
    hero_role: str
    total_price: float
    total_score: float
    equipment_items: List[BuildEquipmentItem]
    attribute_summary: Dict[str, float]
    missing_attributes: List[str]
    overflow_attributes: List[str]
    next_recommendation: str
    overall_comment: str


class ChatMessage(BaseModel):
    role: str
    content: str
    agent_name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None


class ProBuildItem(BaseModel):
    """高分段出装中的单件装备"""
    name: str
    pick_rate: float = 0.0  # 选取率 (0-100)
    win_rate: float = 0.0   # 胜率 (0-100)
    avg_order: float = 0.0  # 平均出装顺序（第几件）


class ProBuildSet(BaseModel):
    """高分段共识出装套装"""
    game: str
    hero_name: str
    source: str = ""          # 数据来源，如 op.gg / 王者营地
    tier: str = ""            # 段位，如 大师+ / 巅峰赛
    patch: str = ""           # 游戏版本
    updated_at: str = ""      # 更新时间
    core_items: List[ProBuildItem] = Field(default_factory=list)  # 核心装备
    boots: List[ProBuildItem] = Field(default_factory=list)       # 鞋子
    optional_items: List[ProBuildItem] = Field(default_factory=list)  # 可选装备
    sample_size: int = 0      # 样本量


class BuildDeviationItem(BaseModel):
    """用户出装与共识出装的单件偏差"""
    name: str
    user_included: bool = False
    pro_pick_rate: float = 0.0
    deviation_score: float = 0.0  # 偏离度分数（越高偏离越大）
    notes: str = ""               # 说明


class BuildDeviationResult(BaseModel):
    """出装偏离分析结果"""
    game: str
    hero_name: str
    pro_build_source: str = ""      # 数据来源
    pro_build_patch: str = ""       # 版本
    consensus_build: List[str] = Field(default_factory=list)  # 共识出装列表
    user_build: List[str] = Field(default_factory=list)       # 用户出装列表
    deviation_items: List[BuildDeviationItem] = Field(default_factory=list)
    consensus_match_rate: float = 0.0  # 共识匹配率（0-100）
    overall_comment: str = ""
