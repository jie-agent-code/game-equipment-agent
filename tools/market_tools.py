import random
from typing import Dict, Any

from models.schemas import MarketTrend


# 模拟市场数据池
GAME_MARKET_BASE = {
    "lol": {
        "avg_price": 2500.0,
        "volatility": 0.2,
    },
    "hok": {
        "avg_price": 2100.0,
        "volatility": 0.15,
    },
}


def query_market_trend(game: str, equipment_name: str = "") -> Dict[str, Any]:
    game_lower = game.lower()
    if game_lower in ("lol", "英雄联盟", "league of legends"):
        game_key = "lol"
    elif game_lower in ("hok", "王者荣耀"):
        game_key = "hok"
    else:
        game_key = "lol"
    base = GAME_MARKET_BASE.get(game_key, GAME_MARKET_BASE["lol"])

    demand_index = random.uniform(30.0, 90.0)
    supply_index = random.uniform(20.0, 80.0)
    trend_mult = 1.0 + (demand_index - supply_index) / 200.0
    avg_price = base["avg_price"] * trend_mult * random.uniform(0.9, 1.1)

    if trend_mult > 1.1:
        trend_str = "rising"
    elif trend_mult < 0.9:
        trend_str = "falling"
    else:
        trend_str = "stable"

    notes = f"{game}市场近期"
    if equipment_name:
        notes += f"【{equipment_name}】"
    if trend_str == "rising":
        notes += "需求旺盛，价格看涨"
    elif trend_str == "falling":
        notes += "供过于求，价格看跌"
    else:
        notes += "供需平衡，价格稳定"

    result = MarketTrend(
        trend=trend_str,
        demand_index=round(demand_index, 2),
        supply_index=round(supply_index, 2),
        avg_price=round(avg_price, 2),
        notes=notes,
    )
    return result.model_dump()
