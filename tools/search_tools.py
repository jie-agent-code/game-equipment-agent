from typing import Dict, Any, List

from tools.crawler import get_equipment_data

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None


def _search_ddg(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    if DDGS is None:
        return []
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results)
            return [
                {
                    "title": r.get("title", ""),
                    "body": r.get("body", ""),
                    "href": r.get("href", ""),
                }
                for r in results
            ]
    except Exception:
        return []


def search_web(query: str, game: str = "", max_results: int = 5) -> Dict[str, Any]:
    """搜索网络获取装备最新价格和市场信息（回退方案）。"""
    search_query = query
    if game:
        search_query = f"{game} {query} 价格"

    results = _search_ddg(search_query, max_results=max_results)

    if not results:
        # fallback: 尝试更宽泛的搜索
        results = _search_ddg(f"{query} 装备 价格", max_results=max_results)

    if not results:
        return {
            "success": False,
            "query": search_query,
            "message": "网络搜索未返回结果，可能因网络环境限制。已切换为内置数据估算。",
            "results": [],
        }

    # 合并前3条结果作为摘要
    summary = "\n".join(
        [f"[{i+1}] {r['title']}: {r['body']}" for i, r in enumerate(results[:3])]
    )

    return {
        "success": True,
        "query": search_query,
        "summary": summary,
        "results": results,
    }


def search_equipment_info(game: str, equipment_name: str) -> Dict[str, Any]:
    """根据游戏和装备名搜索最新信息。优先从官方数据源获取，其次使用网络搜索。"""
    # ========== 第1步：优先从官方数据源获取 ==========
    eq_data = get_equipment_data(game)
    official_info = eq_data.get("data", {}).get(equipment_name)

    if official_info:
        price = official_info.get("price", 0)
        category = official_info.get("category", "未知")
        attributes = official_info.get("attributes", {})
        recipe_price = official_info.get("recipe_price", 0)
        source = eq_data.get("source", "official")
        version = eq_data.get("version", "")

        attr_text = ", ".join([f"{k}: {v}" for k, v in attributes.items()])
        summary = f"{equipment_name} - 价格: {price}金币, 类别: {category}"
        if attr_text:
            summary += f", 属性: {attr_text}"
        if recipe_price:
            summary += f", 合成底价: {recipe_price}金币"
        if version:
            summary += f" (版本: {version})"

        return {
            "success": True,
            "source": f"official_{source}",
            "query": equipment_name,
            "summary": summary,
            "official_data": {
                "name": equipment_name,
                "price": price,
                "recipe_price": recipe_price,
                "category": category,
                "attributes": attributes,
                "version": version,
            },
            "search_results": [],
            "message": f"已从官方数据源获取 {equipment_name} 信息 (来源: {source})",
        }

    # ========== 第2步：官方数据源未找到，回退到网络搜索 ==========
    game_label = game
    if game.lower() in ("lol", "英雄联盟"):
        game_label = "英雄联盟"
        query = f"英雄联盟 {equipment_name} 装备 价格 属性"
    elif game.lower() in ("hok", "王者荣耀"):
        game_label = "王者荣耀"
        query = f"王者荣耀 {equipment_name} 装备 价格 属性"
    else:
        query = f"{game} {equipment_name} 装备 价格"

    web_result = search_web(query, game=game_label, max_results=5)
    web_result["source"] = "web_search"
    web_result["fallback_reason"] = f"官方数据源中未找到 {equipment_name}，已回退到网络搜索"
    return web_result
