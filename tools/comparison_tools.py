from typing import Dict, Any, List

from models.schemas import ComparisonResult, ComparisonItem
from tools.crawler import get_equipment_data, get_role_weights


# 通用属性权重（当没有英雄定位时使用）
GENERAL_ATTRIBUTE_WEIGHTS: Dict[str, float] = {
    "物理攻击": 1.0,
    "法术攻击": 1.0,
    "物理防御": 0.8,
    "法术防御": 0.8,
    "最大生命": 0.6,
    "最大法力": 0.4,
    "攻速": 1.2,
    "暴击率": 1.2,
    "冷却缩减": 1.0,
    "移速": 0.8,
    "物理穿透": 1.0,
    "法术穿透": 1.0,
    "物理吸血": 0.9,
    "法术吸血": 0.9,
    "每5秒回血": 0.3,
    "每5秒回蓝": 0.3,
    "攻击力": 1.0,
    "法术强度": 1.0,
    "护甲": 0.8,
    "魔法抗性": 0.8,
    "生命值": 0.6,
    "法力值": 0.4,
    "攻击速度": 1.2,
    "生命偷取": 0.9,
    "护甲穿透": 1.0,
    "法术穿透": 1.0,
    "技能急速": 1.0,
    "韧性": 0.8,
}


def _calc_attribute_score(attributes: Dict[str, Any], weights: Dict[str, float]) -> float:
    score = 0.0
    for attr_name, attr_value in attributes.items():
        w = weights.get(attr_name, 0.5)
        try:
            v = float(attr_value)
        except (ValueError, TypeError):
            continue
        score += v * w
    return score


def compare_equipments(equipment_names: List[str], game: str) -> Dict[str, Any]:
    """对比多件装备的性价比，返回综合对比结果。

    性价比(value_index)优先使用 recipe_price（最底层基础合成装备总价）计算，
    若不存在则回退到 price（成品售价）。
    """
    eq_data = get_equipment_data(game).get("data", {})
    items: List[ComparisonItem] = []

    for name in equipment_names:
        info = eq_data.get(name)
        if not info:
            items.append(
                ComparisonItem(
                    name=name,
                    price=0,
                    recipe_price=0,
                    category="未知",
                    attribute_score=0,
                    value_index=0,
                    overall_score=0,
                )
            )
            continue

        price = float(info.get("price", 0))
        recipe_price = float(info.get("recipe_price", 0))
        # 若 recipe_price 未设置或异常，回退到成品售价
        effective_price = recipe_price if recipe_price > 0 else price
        category = info.get("category", "未知")
        attributes = info.get("attributes", {})

        attr_score = _calc_attribute_score(attributes, GENERAL_ATTRIBUTE_WEIGHTS)

        if effective_price > 0:
            value_index = (attr_score / effective_price) * 1000
        else:
            value_index = 0.0

        # 综合评分加入类别成熟度微调（大件装备略有加分）
        category_bonus = {"攻击": 1.05, "法术": 1.05, "防御": 1.0, "辅助": 1.0, "打野": 1.03, "移动": 0.95, "鞋子": 0.95}
        bonus = category_bonus.get(category, 1.0)
        overall_score = value_index * bonus

        items.append(
            ComparisonItem(
                name=name,
                price=price,
                recipe_price=recipe_price,
                category=category,
                attribute_score=round(attr_score, 2),
                value_index=round(value_index, 4),
                overall_score=round(overall_score, 4),
            )
        )

    if not items:
        return ComparisonResult(
            game=game,
            items=[],
            best_value="",
            best_overall="",
            suggestion="未找到任何装备数据，请检查装备名称或游戏类型。",
        ).model_dump()

    # 排序找出最佳
    best_value_item = max(items, key=lambda x: x.value_index)
    best_overall_item = max(items, key=lambda x: x.overall_score)

    suggestion_lines = [
        f"对比装备数量：{len(items)}件",
        f"最高性价比：【{best_value_item.name}】（{best_value_item.value_index:.2f}分/千金币）",
        f"最佳综合：【{best_overall_item.name}】（综合评分{best_overall_item.overall_score:.2f}）",
    ]

    # 给出购买优先级建议
    sorted_items = sorted(items, key=lambda x: x.overall_score, reverse=True)
    priority = " > ".join([f"{i+1}.{x.name}" for i, x in enumerate(sorted_items)])
    suggestion_lines.append(f"购买优先级：{priority}")

    result = ComparisonResult(
        game=game,
        items=items,
        best_value=best_value_item.name,
        best_overall=best_overall_item.name,
        suggestion="\n".join(suggestion_lines),
    )
    return result.model_dump()
