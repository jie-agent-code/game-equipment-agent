from typing import Dict, Any

from models.schemas import EquipmentInput, PriceResult
from tools.crawler import get_equipment_data


LOL_QUALITY_MULTIPLIERS = {
    "普通": 1.0,
    "稀有": 1.5,
    "史诗": 2.5,
    "传说": 4.0,
}

LOL_ATTRIBUTE_WEIGHTS = {
    "攻击力": 35.0,
    "法术强度": 35.0,
    "护甲": 20.0,
    "魔法抗性": 20.0,
    "生命值": 0.3,
    "法力值": 0.5,
    "攻击速度": 25.0,
    "暴击率": 40.0,
    "冷却缩减": 30.0,
    "移动速度": 12.0,
    "生命偷取": 37.5,
    "护甲穿透": 35.0,
    "法术穿透": 35.0,
}


def calculate_equipment_price(equipment: Dict[str, Any]) -> Dict[str, Any]:
    data = EquipmentInput(**equipment)
    game_lower = data.game.lower()

    # 王者荣耀：直接返回游戏内固定金币价格
    if game_lower in ("hok", "王者荣耀"):
        eq_data = get_equipment_data(data.game).get("data", {})
        info = eq_data.get(data.name)
        if info:
            price = float(info.get("price", 0))
            category = info.get("category", "")
            reasoning = f"王者荣耀官方固定价格：{data.name}（{category}），售价{int(price)}金币"
        else:
            # 未找到时 fallback 到属性估算（带明显提示）
            price = 2000.0
            reasoning = f"未在数据库中找到【{data.name}】的固定价格，使用默认估算值{int(price)}金币，建议核对装备名称"

        result = PriceResult(
            base_price=round(price, 2),
            market_adjusted_price=round(price, 2),
            price_range_low=round(price, 2),
            price_range_high=round(price, 2),
            currency="金币",
            reasoning=reasoning,
        )
        return result.model_dump()

    # 英雄联盟：保留原有浮动公式
    if game_lower in ("lol", "英雄联盟", "league of legends"):
        multipliers = LOL_QUALITY_MULTIPLIERS
        weights = LOL_ATTRIBUTE_WEIGHTS
        base = 300.0
    else:
        multipliers = LOL_QUALITY_MULTIPLIERS
        weights = LOL_ATTRIBUTE_WEIGHTS
        base = 300.0

    quality_mult = multipliers.get(data.quality, 1.0)
    level_mult = 1.0 + (data.level - 1) * 0.1

    attr_value = 0.0
    for attr in data.attributes:
        w = weights.get(attr.name, 10.0)
        try:
            v = float(attr.value)
        except (ValueError, TypeError):
            v = 0.0
        attr_value += v * w

    base_price = base * quality_mult * level_mult + attr_value

    result = PriceResult(
        base_price=round(base_price, 2),
        market_adjusted_price=round(base_price, 2),
        price_range_low=round(base_price * 0.85, 2),
        price_range_high=round(base_price * 1.15, 2),
        currency="CNY",
        reasoning=f"基于{data.game}装备体系，品质{data.quality}倍率{quality_mult}，等级{data.level}倍率{level_mult:.2f}，属性价值{attr_value:.2f}",
    )
    return result.model_dump()
