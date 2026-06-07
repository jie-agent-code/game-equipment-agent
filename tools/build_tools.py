from typing import Dict, Any, List, Optional

from models.schemas import (
    BuildAnalysisResult, BuildEquipmentItem,
    BuildDeviationResult, BuildDeviationItem,
)
from tools.crawler import (
    get_equipment_data, get_hero_data, get_hero_role, get_role_weights, get_pro_build,
)


def _normalize_attr_name(name: str) -> str:
    """统一属性名称，便于匹配权重"""
    mapping = {
        "物理攻击": "物理攻击",
        "法术攻击": "法术攻击",
        "物理防御": "物理防御",
        "法术防御": "法术防御",
        "最大生命": "最大生命",
        "最大法力": "最大法力",
        "攻速": "攻速",
        "暴击率": "暴击率",
        "冷却缩减": "冷却缩减",
        "移速": "移速",
        "物理穿透": "物理穿透",
        "法术穿透": "法术穿透",
        "物理吸血": "物理吸血",
        "法术吸血": "法术吸血",
        "每5秒回血": "每5秒回血",
        "每5秒回蓝": "每5秒回蓝",
        # LOL 属性映射
        "攻击力": "物理攻击",
        "法术强度": "法术攻击",
        "护甲": "物理防御",
        "魔法抗性": "法术防御",
        "生命值": "最大生命",
        "法力值": "最大法力",
        "攻击速度": "攻速",
        "生命偷取": "物理吸血",
        "护甲穿透": "物理穿透",
        "技能急速": "冷却缩减",
        "移动速度": "移速",
    }
    return mapping.get(name, name)


def analyze_hero_build(hero_name: str, equipment_names: List[str], game: str) -> Dict[str, Any]:
    """分析指定英雄的出装收益，返回总评分与建议。"""
    eq_data = get_equipment_data(game).get("data", {})
    hero_role = get_hero_role(game, hero_name)
    role_weights = get_role_weights(hero_role) if hero_role else {}

    if not role_weights:
        # 无法识别英雄时 fallback 到通用权重
        role_weights = {
            "物理攻击": 1.0, "法术攻击": 1.0, "攻速": 1.0, "暴击率": 1.0,
            "冷却缩减": 1.0, "移速": 0.8, "物理穿透": 1.0, "法术穿透": 1.0,
            "最大生命": 0.8, "物理防御": 0.8, "法术防御": 0.8,
        }

    total_price = 0.0
    equipment_items: List[BuildEquipmentItem] = []
    attr_summary: Dict[str, float] = {}

    for name in equipment_names:
        info = eq_data.get(name)
        if not info:
            equipment_items.append(
                BuildEquipmentItem(
                    name=name,
                    price=0,
                    contribution_score=0,
                    synergy_score=0,
                    notes="未找到该装备数据",
                )
            )
            continue

        price = float(info.get("price", 0))
        attributes = info.get("attributes", {})
        total_price += price

        # 计算该装备对英雄的贡献分
        contribution = 0.0
        matched_attrs = 0
        for attr_name, attr_value in attributes.items():
            norm_name = _normalize_attr_name(attr_name)
            w = role_weights.get(norm_name, 0.3)
            try:
                v = float(attr_value)
            except (ValueError, TypeError):
                continue
            contribution += v * w
            matched_attrs += 1
            attr_summary[norm_name] = attr_summary.get(norm_name, 0.0) + v

        # 协同分：匹配的属性越多，协同越好
        synergy = min(1.0, matched_attrs / max(len(attributes), 1)) * 100
        # 大件装备略有基础分加成
        base_bonus = 5.0 if price >= 2000 else 0.0
        contribution_score = round(contribution + base_bonus, 2)
        synergy_score = round(synergy, 2)

        equipment_items.append(
            BuildEquipmentItem(
                name=name,
                price=price,
                contribution_score=contribution_score,
                synergy_score=synergy_score,
                notes=f"{'核心装备' if contribution_score >= 50 else '可选装备'}，协同度{synergy_score:.0f}%",
            )
        )

    # 总评分 = 各装备贡献分之和 + 总价合理性微调
    total_score = sum(item.contribution_score for item in equipment_items)
    if total_price > 15000:
        total_score -= (total_price - 15000) / 1000  # 超贵出装略扣分
    total_score = round(max(0, total_score), 2)

    # 缺失属性：权重高但出装中几乎没有的属性
    missing_threshold = 1.0
    missing_attributes: List[str] = []
    for attr, weight in role_weights.items():
        if weight >= 1.2 and attr_summary.get(attr, 0) < missing_threshold:
            missing_attributes.append(attr)

    # 溢出属性：某属性堆叠过多（简单阈值判断）
    overflow_attributes: List[str] = []
    overflow_limits = {"攻速": 2.0, "暴击率": 1.0, "冷却缩减": 0.4, "移速": 0.6, "物理攻击": 500, "法术攻击": 500}
    for attr, total_val in attr_summary.items():
        limit = overflow_limits.get(attr)
        if limit and total_val > limit:
            overflow_attributes.append(f"{attr}({total_val:.0f})")

    # 推荐下一件装备
    next_recommendation = "暂无推荐"
    if missing_attributes:
        # 从同游戏所有装备中找含缺失属性且价格适中的
        candidates = []
        for eq_name, eq_info in eq_data.items():
            if eq_name in equipment_names:
                continue
            eq_attrs = eq_info.get("attributes", {})
            eq_price = float(eq_info.get("price", 0))
            score = 0.0
            for attr in missing_attributes:
                norm = _normalize_attr_name(attr)
                if norm in [_normalize_attr_name(a) for a in eq_attrs.keys()]:
                    score += role_weights.get(norm, 1.0)
            if score > 0:
                candidates.append((eq_name, score, eq_price))
        if candidates:
            candidates.sort(key=lambda x: (-x[1], x[2]))
            best = candidates[0]
            next_recommendation = f"{best[0]}（{int(best[2])}金币）——弥补{', '.join(missing_attributes[:2])}"

    overall_comment = f"【{hero_name}】当前出装总评分为{total_score}分，总价{int(total_price)}金币。"
    if hero_role:
        overall_comment += f"英雄定位：{hero_role}。"
    if missing_attributes:
        overall_comment += f"缺失关键属性：{', '.join(missing_attributes)}。"
    if overflow_attributes:
        overall_comment += f"属性溢出：{', '.join(overflow_attributes)}。"
    else:
        overall_comment += "当前出装属性分布较为均衡。"

    result = BuildAnalysisResult(
        game=game,
        hero_name=hero_name,
        hero_role=hero_role or "未知",
        total_price=round(total_price, 2),
        total_score=total_score,
        equipment_items=equipment_items,
        attribute_summary=attr_summary,
        missing_attributes=missing_attributes,
        overflow_attributes=overflow_attributes,
        next_recommendation=next_recommendation,
        overall_comment=overall_comment,
    )
    return result.model_dump()


def analyze_build_deviation(
    hero_name: str, equipment_names: List[str], game: str
) -> Dict[str, Any]:
    """分析用户出装与高分段共识出装的偏离度。

    返回用户出装与共识出装的重合率、偏离装备列表及调整建议。
    """
    pro_build_result = get_pro_build(game, hero_name)
    pro_data = pro_build_result.get("data")

    if not pro_data:
        return BuildDeviationResult(
            game=game,
            hero_name=hero_name,
            pro_build_source=pro_build_result.get("source", "none"),
            pro_build_patch="",
            consensus_build=[],
            user_build=equipment_names,
            deviation_items=[],
            consensus_match_rate=0.0,
            overall_comment="未找到该英雄的高分段共识出装数据，无法进行偏离分析。",
        ).model_dump()

    # 提取共识出装的所有装备名称（核心 + 鞋子 + 可选，按选取率排序）
    all_pro_items: List[Dict[str, Any]] = []
    for item in pro_data.get("core_items", []):
        all_pro_items.append({**item, "category": "core"})
    for item in pro_data.get("boots", []):
        all_pro_items.append({**item, "category": "boots"})
    for item in pro_data.get("optional_items", []):
        all_pro_items.append({**item, "category": "optional"})

    # 按选取率降序排列
    all_pro_items.sort(key=lambda x: x.get("pick_rate", 0), reverse=True)

    # 取前 6 件作为标准共识出装（六神装）
    consensus_top6 = [item["name"] for item in all_pro_items[:6]]
    consensus_names = set(consensus_top6)
    user_names = set(equipment_names)

    # 计算匹配率
    match_count = len(consensus_names & user_names)
    match_rate = (match_count / max(len(consensus_names), 1)) * 100

    # 逐件分析偏离
    deviation_items: List[BuildDeviationItem] = []

    # 1. 分析共识装备中用户缺失的
    for item in all_pro_items[:6]:
        name = item["name"]
        pick_rate = item.get("pick_rate", 0)
        user_has = name in user_names

        if not user_has:
            # 缺失核心装备的偏离度较高
            category = item.get("category", "")
            base_deviation = 30.0 if category == "core" else 20.0 if category == "boots" else 15.0
            deviation_score = base_deviation + (pick_rate / 100) * 20

            deviation_items.append(
                BuildDeviationItem(
                    name=name,
                    user_included=False,
                    pro_pick_rate=pick_rate,
                    deviation_score=round(deviation_score, 2),
                    notes=f"高分段选取率 {pick_rate:.1f}%，但你未选择此装备",
                )
            )

    # 2. 分析用户装备中不在共识出装的（可能的偏离）
    for user_item in equipment_names:
        if user_item not in consensus_names:
            # 在共识列表中查找是否有相似的装备
            similar_pick_rate = 0.0
            for pro_item in all_pro_items[6:]:  # 在可选装备中查找
                if pro_item["name"] == user_item:
                    similar_pick_rate = pro_item.get("pick_rate", 0)
                    break

            if similar_pick_rate > 0:
                deviation_score = 10.0 + (similar_pick_rate / 100) * 10
                notes = f"不在共识前6，但在可选列表中（选取率 {similar_pick_rate:.1f}%）"
            else:
                deviation_score = 25.0
                notes = "不在高分段共识出装中，可能是冷门/非主流选择"

            deviation_items.append(
                BuildDeviationItem(
                    name=user_item,
                    user_included=True,
                    pro_pick_rate=similar_pick_rate,
                    deviation_score=round(deviation_score, 2),
                    notes=notes,
                )
            )

    # 3. 生成总体评价
    if match_rate >= 80:
        comment = f"✅ 你的出装与高分段共识高度重合（{match_rate:.0f}%），非常标准！"
    elif match_rate >= 60:
        comment = f"⚠️ 你的出装与高分段共识部分重合（{match_rate:.0f}%），有几件装备可以调整"
    elif match_rate >= 40:
        comment = f"❗ 你的出装与高分段共识偏离较大（{match_rate:.0f}%），建议参考下方推荐调整"
    else:
        comment = f"🔴 你的出装与高分段共识偏离严重（{match_rate:.0f}%），强烈建议参考推荐出装"

    patch = pro_data.get("patch", "")
    source = pro_build_result.get("source", "builtin")
    tier = pro_data.get("tier", "")
    sample = pro_data.get("sample_size", 0)

    comment += f"\n📊 数据来源：{source} | 段位：{tier}"
    if patch:
        comment += f" | 版本：{patch}"
    if sample:
        comment += f" | 样本量：{sample}场"

    # 按偏离度排序
    deviation_items.sort(key=lambda x: x.deviation_score, reverse=True)

    return BuildDeviationResult(
        game=game,
        hero_name=hero_name,
        pro_build_source=source,
        pro_build_patch=patch,
        consensus_build=consensus_top6,
        user_build=equipment_names,
        deviation_items=deviation_items,
        consensus_match_rate=round(match_rate, 2),
        overall_comment=comment,
    ).model_dump()
