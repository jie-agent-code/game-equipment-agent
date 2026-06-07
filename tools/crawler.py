import json
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

import httpx

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    from playwright.async_api import async_playwright
except ImportError:
    async_playwright = None

DATA_DIR = Path(__file__).parent.parent / "data"
EQUIPMENT_CACHE = DATA_DIR / "equipment_cache.json"
HERO_CACHE = DATA_DIR / "hero_cache.json"
PRO_BUILD_CACHE = DATA_DIR / "pro_build_cache.json"

# ==================== 内置王者荣耀装备数据 ====================
BUILTIN_HOK_EQUIPMENT: Dict[str, Any] = {
    # 攻击类
    "无尽战刃": {"price": 2140, "category": "攻击", "attributes": {"物理攻击": 110, "暴击率": 0.25}},
    "破军": {"price": 2950, "category": "攻击", "attributes": {"物理攻击": 180}},
    "泣血之刃": {"price": 1740, "category": "攻击", "attributes": {"物理攻击": 100, "物理吸血": 0.25}},
    "暗影战斧": {"price": 2090, "category": "攻击", "attributes": {"物理攻击": 85, "冷却缩减": 0.15, "最大生命": 500}},
    "破晓": {"price": 3400, "category": "攻击", "attributes": {"物理攻击": 50, "攻速": 0.35, "暴击率": 0.15}},
    "闪电匕首": {"price": 1840, "category": "攻击", "attributes": {"攻速": 0.35, "暴击率": 0.15, "移速": 0.05}},
    "影刃": {"price": 2070, "category": "攻击", "attributes": {"攻速": 0.35, "暴击率": 0.25, "移速": 0.05}},
    "宗师之力": {"price": 2100, "category": "攻击", "attributes": {"物理攻击": 80, "暴击率": 0.20, "最大生命": 500}},
    "碎星锤": {"price": 2100, "category": "攻击", "attributes": {"物理攻击": 80, "冷却缩减": 0.10}},
    "名刀·司命": {"price": 1900, "category": "攻击", "attributes": {"物理攻击": 60, "冷却缩减": 0.05}},
    "纯净苍穹": {"price": 2120, "category": "攻击", "attributes": {"物理攻击": 100, "冷却缩减": 0.10, "最大生命": 500}},
    "逐日之弓": {"price": 2100, "category": "攻击", "attributes": {"攻速": 0.15, "暴击率": 0.10, "物理攻击": 50}},
    "末世": {"price": 2160, "category": "攻击", "attributes": {"物理攻击": 60, "攻速": 0.30}},
    "制裁之刃": {"price": 1860, "category": "攻击", "attributes": {"物理攻击": 100, "物理吸血": 0.10}},
    "寒霜袭侵": {"price": 1980, "category": "攻击", "attributes": {"物理攻击": 80, "最大生命": 600}},
    "铸梦·逐风": {"price": 2190, "category": "攻击", "attributes": {"物理攻击": 100, "暴击率": 0.15, "冷却缩减": 0.05}},
    "风暴巨剑": {"price": 910, "category": "攻击", "attributes": {"物理攻击": 80}},
    "日冕": {"price": 790, "category": "攻击", "attributes": {"物理攻击": 40, "冷却缩减": 0.05, "最大生命": 300}},
    "雷鸣刃": {"price": 450, "category": "攻击", "attributes": {"物理攻击": 40}},
    "吸血之镰": {"price": 410, "category": "攻击", "attributes": {"物理攻击": 10, "物理吸血": 0.08}},
    "陨星": {"price": 1080, "category": "攻击", "attributes": {"物理攻击": 45, "冷却缩减": 0.10}},
    "穿云弓": {"price": 1100, "category": "攻击", "attributes": {"攻速": 0.10, "物理攻击": 40}},
    "速击之枪": {"price": 890, "category": "攻击", "attributes": {"攻速": 0.25}},
    "匕首": {"price": 290, "category": "攻击", "attributes": {"攻速": 0.10}},
    "搏击拳套": {"price": 320, "category": "攻击", "attributes": {"暴击率": 0.08}},
    # 法术类
    "博学者之怒": {"price": 2300, "category": "法术", "attributes": {"法术攻击": 240}},
    "虚无法杖": {"price": 2110, "category": "法术", "attributes": {"法术攻击": 240, "最大生命": 300}},
    "回响之杖": {"price": 2100, "category": "法术", "attributes": {"法术攻击": 240, "移速": 0.07}},
    "痛苦面具": {"price": 2040, "category": "法术", "attributes": {"法术攻击": 120, "冷却缩减": 0.05, "最大生命": 800}},
    "辉月": {"price": 1990, "category": "法术", "attributes": {"法术攻击": 160, "冷却缩减": 0.10}},
    "贤者之书": {"price": 2990, "category": "法术", "attributes": {"法术攻击": 400, "冷却缩减": 0.10}},
    "噬神之书": {"price": 2090, "category": "法术", "attributes": {"法术攻击": 180, "冷却缩减": 0.10, "最大生命": 800}},
    "日暮之流": {"price": 2120, "category": "法术", "attributes": {"法术攻击": 200, "冷却缩减": 0.10}},
    "凝冰之息": {"price": 2100, "category": "法术", "attributes": {"法术攻击": 160, "最大生命": 600, "冷却缩减": 0.05}},
    "时之预言": {"price": 2090, "category": "法术", "attributes": {"法术攻击": 140, "物理防御": 140, "法术防御": 140}},
    "梦魇之牙": {"price": 2050, "category": "法术", "attributes": {"法术攻击": 240, "冷却缩减": 0.05, "移速": 0.05}},
    "圣杯": {"price": 1900, "category": "法术", "attributes": {"法术攻击": 180, "冷却缩减": 0.15, "每5秒回蓝": 25}},
    "巫术法杖": {"price": 2120, "category": "法术", "attributes": {"法术攻击": 140, "最大生命": 500, "移速": 0.08}},
    "元素杖": {"price": 540, "category": "法术", "attributes": {"法术攻击": 80}},
    "大棒": {"price": 820, "category": "法术", "attributes": {"法术攻击": 120}},
    "咒术典籍": {"price": 300, "category": "法术", "attributes": {"法术攻击": 40}},
    "蓝宝石": {"price": 220, "category": "法术", "attributes": {"最大法力": 300}},
    "红宝石": {"price": 300, "category": "法术", "attributes": {"最大生命": 300}},
    # 防御类
    "不祥征兆": {"price": 2180, "category": "防御", "attributes": {"物理防御": 270, "最大生命": 1200}},
    "魔女斗篷": {"price": 2080, "category": "防御", "attributes": {"法术防御": 200, "最大生命": 1000}},
    "反伤刺甲": {"price": 1910, "category": "防御", "attributes": {"物理攻击": 30, "物理防御": 400}},
    "红莲斗篷": {"price": 1830, "category": "防御", "attributes": {"物理防御": 240, "最大生命": 1000}},
    "霸者重装": {"price": 2070, "category": "防御", "attributes": {"最大生命": 2000, "每5秒回血": 100}},
    "不死鸟之眼": {"price": 2100, "category": "防御", "attributes": {"法术防御": 240, "每5秒回血": 50, "最大生命": 1200}},
    "极寒风暴": {"price": 2100, "category": "防御", "attributes": {"物理防御": 360, "冷却缩减": 0.20, "最大法力": 500}},
    "冰痕之握": {"price": 2020, "category": "防御", "attributes": {"物理防御": 240, "冷却缩减": 0.10, "最大生命": 500, "物理攻击": 40}},
    "血魔之怒": {"price": 2120, "category": "防御", "attributes": {"物理攻击": 40, "最大生命": 1200}},
    "暴烈之甲": {"price": 1950, "category": "防御", "attributes": {"物理攻击": 60, "物理防御": 220, "最大生命": 900}},
    "怒魂": {"price": 2200, "category": "防御", "attributes": {"物理攻击": 80, "最大生命": 800}},
    "布甲": {"price": 220, "category": "防御", "attributes": {"物理防御": 90}},
    "抗魔披风": {"price": 220, "category": "防御", "attributes": {"法术防御": 90}},
    "神隐斗篷": {"price": 1020, "category": "防御", "attributes": {"法术防御": 120, "最大生命": 700}},
    "雪山圆盾": {"price": 900, "category": "防御", "attributes": {"物理防御": 110, "冷却缩减": 0.10, "最大法力": 400}},
    "力量腰带": {"price": 900, "category": "防御", "attributes": {"最大生命": 1000}},
    "守护者之铠": {"price": 730, "category": "防御", "attributes": {"物理防御": 210}},
    # 辅助类
    "近卫荣耀": {"price": 1900, "category": "辅助", "attributes": {"最大生命": 1200, "移速": 0.08}},
    "救赎之翼": {"price": 1900, "category": "辅助", "attributes": {"最大生命": 1200, "移速": 0.08}},
    "奔狼纹章": {"price": 1900, "category": "辅助", "attributes": {"最大生命": 1200, "移速": 0.08, "冷却缩减": 0.10}},
    "极影": {"price": 1900, "category": "辅助", "attributes": {"最大生命": 1200, "移速": 0.08, "冷却缩减": 0.10}},
    "星泉": {"price": 1900, "category": "辅助", "attributes": {"最大生命": 1200, "移速": 0.08}},
    "学识宝石": {"price": 300, "category": "辅助", "attributes": {"移速": 0.05}},
    # 打野类
    "贪婪之噬": {"price": 2160, "category": "打野", "attributes": {"物理攻击": 60, "冷却缩减": 0.15}},
    "符文大剑": {"price": 2160, "category": "打野", "attributes": {"法术攻击": 180, "冷却缩减": 0.10}},
    "巨人之握": {"price": 2160, "category": "打野", "attributes": {"最大生命": 1200, "冷却缩减": 0.10}},
    "浴火之怒": {"price": 2160, "category": "打野", "attributes": {"最大生命": 800, "移速": 0.05, "物理防御": 100, "法术防御": 100}},
    # 鞋子
    "抵抗之靴": {"price": 710, "category": "移动", "attributes": {"法术防御": 110, "移速": 0.60}},
    "急速战靴": {"price": 710, "category": "移动", "attributes": {"攻速": 0.25, "移速": 0.60}},
    "冷静之靴": {"price": 710, "category": "移动", "attributes": {"冷却缩减": 0.15, "移速": 0.60}},
    "秘法之靴": {"price": 710, "category": "移动", "attributes": {"法术穿透": 50, "移速": 0.60}},
    "影忍之足": {"price": 710, "category": "移动", "attributes": {"物理防御": 110, "移速": 0.60}},
    "疾步之靴": {"price": 530, "category": "移动", "attributes": {"移速": 0.80}},
}

# 自动为王者荣耀基础装备设置 recipe_price = price
_HOK_BASE_NAMES = {
    "匕首", "搏击拳套", "吸血之镰", "雷鸣刃", "风暴巨剑", "日冕", "陨星", "穿云弓", "速击之枪",
    "元素杖", "大棒", "咒术典籍", "蓝宝石", "红宝石",
    "布甲", "抗魔披风", "神隐斗篷", "雪山圆盾", "力量腰带", "守护者之铠",
    "学识宝石", "疾步之靴",
}
for _name in _HOK_BASE_NAMES:
    if _name in BUILTIN_HOK_EQUIPMENT:
        BUILTIN_HOK_EQUIPMENT[_name].setdefault("recipe_price", BUILTIN_HOK_EQUIPMENT[_name]["price"])

# 为常见大件装备手动设置 recipe_price（基于近似合成路径，仅供参考）
_HOK_RECIPE_OVERRIDES = {
    "无尽战刃": 1680,   # 风暴巨剑 910 + 搏击拳套 320 + 雷鸣刃 450
    "泣血之刃": 1320,   # 吸血之镰 410 + 风暴巨剑 910
    "暗影战斧": 1870,   # 日冕 790 + 陨星 1080
    "碎星锤": 1870,     # 日冕 790 + 陨星 1080
    "逐日之弓": 1990,   # 穿云弓 1100 + 速击之枪 890
    "制裁之刃": 1320,   # 风暴巨剑 910 + 吸血之镰 410
}
for _name, _price in _HOK_RECIPE_OVERRIDES.items():
    if _name in BUILTIN_HOK_EQUIPMENT:
        BUILTIN_HOK_EQUIPMENT[_name]["recipe_price"] = _price

# ==================== 内置英雄联盟装备数据 ====================
BUILTIN_LOL_EQUIPMENT: Dict[str, Any] = {
    "无尽之刃": {"price": 3400, "category": "攻击", "attributes": {"攻击力": 80, "暴击率": 0.25}},
    "饮血剑": {"price": 3400, "category": "攻击", "attributes": {"攻击力": 80, "生命偷取": 0.20}},
    "海妖杀手": {"price": 3400, "category": "攻击", "attributes": {"攻击力": 65, "攻速": 0.25, "暴击率": 0.20}},
    "不朽盾弓": {"price": 3400, "category": "攻击", "attributes": {"攻击力": 50, "攻速": 0.20, "暴击率": 0.20, "生命偷取": 0.10}},
    "狂风之力": {"price": 3400, "category": "攻击", "attributes": {"攻击力": 60, "攻速": 0.20, "暴击率": 0.20}},
    "疾射火炮": {"price": 2600, "category": "攻击", "attributes": {"攻击力": 35, "攻速": 0.15, "暴击率": 0.20}},
    "斯塔缇克电刃": {"price": 2600, "category": "攻击", "attributes": {"攻击力": 40, "攻速": 0.15, "暴击率": 0.20}},
    "幻影之舞": {"price": 2600, "category": "攻击", "attributes": {"攻击力": 20, "攻速": 0.25, "暴击率": 0.20, "移动速度": 0.07}},
    "多米尼克领主的致意": {"price": 3000, "category": "攻击", "attributes": {"攻击力": 40, "护甲穿透": 0.35, "暴击率": 0.25}},
    "收集者": {"price": 3000, "category": "攻击", "attributes": {"攻击力": 55, "暴击率": 0.20, "护甲穿透": 0.18}},
    "幽梦之灵": {"price": 3000, "category": "攻击", "attributes": {"攻击力": 60, "技能急速": 15, "护甲穿透": 0.18}},
    "德拉克萨的暮刃": {"price": 3100, "category": "攻击", "attributes": {"攻击力": 60, "技能急速": 20, "护甲穿透": 0.18}},
    "暗行者之爪": {"price": 3100, "category": "攻击", "attributes": {"攻击力": 60, "技能急速": 20, "护甲穿透": 0.18}},
    "赛瑞尔达的怨恨": {"price": 3200, "category": "攻击", "attributes": {"攻击力": 45, "技能急速": 20, "护甲穿透": 0.30}},
    "黑色切割者": {"price": 3100, "category": "攻击", "attributes": {"攻击力": 50, "技能急速": 25, "生命值": 450}},
    "三相之力": {"price": 3333, "category": "攻击", "attributes": {"攻击力": 35, "攻速": 0.35, "生命值": 300, "技能急速": 20}},
    "死亡之舞": {"price": 3300, "category": "攻击", "attributes": {"攻击力": 55, "护甲": 45, "技能急速": 15}},
    "玛莫提乌斯之噬": {"price": 2900, "category": "攻击", "attributes": {"攻击力": 40, "魔法抗性": 40, "技能急速": 20}},
    "守护天使": {"price": 3000, "category": "攻击", "attributes": {"攻击力": 45, "护甲": 40}},
    "灭世者的死亡之帽": {"price": 3600, "category": "法术", "attributes": {"法术强度": 120}},
    "虚空之杖": {"price": 2800, "category": "法术", "attributes": {"法术强度": 65, "法术穿透": 0.40}},
    "中娅沙漏": {"price": 2600, "category": "法术", "attributes": {"法术强度": 80, "护甲": 45, "技能急速": 15}},
    "女妖面纱": {"price": 2600, "category": "法术", "attributes": {"法术强度": 80, "魔法抗性": 45, "技能急速": 10}},
    "瑞莱的冰晶节杖": {"price": 2600, "category": "法术", "attributes": {"法术强度": 75, "生命值": 400}},
    "兰德里的苦楚": {"price": 3200, "category": "法术", "attributes": {"法术强度": 80, "技能急速": 20, "法力值": 600}},
    "卢登的伙伴": {"price": 3200, "category": "法术", "attributes": {"法术强度": 90, "技能急速": 20, "法力值": 600}},
    "莫雷洛秘典": {"price": 2200, "category": "法术", "attributes": {"法术强度": 90, "生命值": 250, "技能急速": 15}},
    "纳什之牙": {"price": 3000, "category": "法术", "attributes": {"法术强度": 90, "攻速": 0.50, "技能急速": 15}},
    "星界驱驰": {"price": 3000, "category": "法术", "attributes": {"法术强度": 80, "生命值": 250, "技能急速": 30, "移动速度": 0.05}},
    "炽天使之拥": {"price": 2900, "category": "法术", "attributes": {"法术强度": 80, "法力值": 860, "技能急速": 25}},
    "荆棘之甲": {"price": 2700, "category": "防御", "attributes": {"护甲": 350, "生命值": 350}},
    "兰顿之兆": {"price": 2700, "category": "防御", "attributes": {"护甲": 80, "生命值": 350}},
    "振奋盔甲": {"price": 2900, "category": "防御", "attributes": {"魔法抗性": 60, "生命值": 450, "技能急速": 10, "生命回复": 1.0}},
    "日炎圣盾": {"price": 2700, "category": "防御", "attributes": {"护甲": 50, "生命值": 450, "技能急速": 10}},
    "霜火护手": {"price": 2800, "category": "防御", "attributes": {"护甲": 50, "生命值": 450, "技能急速": 15}},
    "钢铁烈阳之匣": {"price": 2200, "category": "辅助", "attributes": {"护甲": 30, "魔法抗性": 30, "技能急速": 15, "生命值": 200}},
    "救赎": {"price": 2300, "category": "辅助", "attributes": {"生命值": 200, "法力回复": 1.0, "技能急速": 15}},
    "舒瑞亚的战歌": {"price": 2300, "category": "辅助", "attributes": {"生命值": 200, "法力回复": 1.0, "技能急速": 20, "移动速度": 0.05}},
    "狂战士胫甲": {"price": 1100, "category": "鞋子", "attributes": {"攻速": 0.35, "移动速度": 45}},
    "法师之靴": {"price": 1100, "category": "鞋子", "attributes": {"法术穿透": 18, "移动速度": 45}},
    "水银之靴": {"price": 1100, "category": "鞋子", "attributes": {"魔法抗性": 25, "移动速度": 45, "韧性": 0.30}},
    "铁板靴": {"price": 1100, "category": "鞋子", "attributes": {"护甲": 25, "移动速度": 45}},
    "明朗之靴": {"price": 1100, "category": "鞋子", "attributes": {"技能急速": 20, "移动速度": 45}},
}

# ==================== 内置王者荣耀英雄数据 ====================
BUILTIN_HOK_HEROES: Dict[str, Any] = {
    "后羿": {"role": "射手", "attributes": {"攻速收益": 1.5, "暴击收益": 1.5, "物理攻击收益": 1.2, "移速收益": 0.8}},
    "鲁班七号": {"role": "射手", "attributes": {"攻速收益": 1.4, "暴击收益": 1.4, "物理攻击收益": 1.3, "移速收益": 0.7}},
    "孙尚香": {"role": "射手", "attributes": {"攻速收益": 1.2, "暴击收益": 1.6, "物理攻击收益": 1.4, "移速收益": 0.8}},
    "虞姬": {"role": "射手", "attributes": {"攻速收益": 1.3, "暴击收益": 1.3, "物理攻击收益": 1.4, "移速收益": 0.9}},
    "马可波罗": {"role": "射手", "attributes": {"攻速收益": 1.8, "暴击收益": 1.0, "物理攻击收益": 1.0, "移速收益": 1.0}},
    "公孙离": {"role": "射手", "attributes": {"攻速收益": 1.5, "暴击收益": 1.3, "物理攻击收益": 1.2, "移速收益": 1.1}},
    "李元芳": {"role": "射手", "attributes": {"攻速收益": 1.3, "暴击收益": 1.4, "物理攻击收益": 1.3, "移速收益": 0.9}},
    "狄仁杰": {"role": "射手", "attributes": {"攻速收益": 1.4, "暴击收益": 1.3, "物理攻击收益": 1.2, "移速收益": 0.8}},
    "黄忠": {"role": "射手", "attributes": {"攻速收益": 1.3, "暴击收益": 1.5, "物理攻击收益": 1.3, "移速收益": 0.6}},
    "百里守约": {"role": "射手", "attributes": {"攻速收益": 0.8, "暴击收益": 0.5, "物理攻击收益": 1.8, "移速收益": 0.8}},
    "伽罗": {"role": "射手", "attributes": {"攻速收益": 1.4, "暴击收益": 1.5, "物理攻击收益": 1.2, "移速收益": 0.7}},
    "蒙犽": {"role": "射手", "attributes": {"攻速收益": 1.2, "暴击收益": 1.3, "物理攻击收益": 1.3, "移速收益": 0.8}},
    "戈娅": {"role": "射手", "attributes": {"攻速收益": 1.4, "暴击收益": 1.3, "物理攻击收益": 1.2, "移速收益": 1.0}},
    "艾琳": {"role": "射手", "attributes": {"攻速收益": 1.5, "暴击收益": 1.2, "法术攻击收益": 1.3, "移速收益": 0.9}},
    "安琪拉": {"role": "法师", "attributes": {"法术攻击收益": 1.6, "冷却缩减收益": 1.3, "法术穿透收益": 1.2, "移速收益": 0.8}},
    "妲己": {"role": "法师", "attributes": {"法术攻击收益": 1.7, "冷却缩减收益": 1.2, "法术穿透收益": 1.1, "移速收益": 0.7}},
    "王昭君": {"role": "法师", "attributes": {"法术攻击收益": 1.5, "冷却缩减收益": 1.3, "法术穿透收益": 1.2, "移速收益": 0.8}},
    "貂蝉": {"role": "法师", "attributes": {"法术攻击收益": 1.4, "冷却缩减收益": 1.5, "法术穿透收益": 1.0, "移速收益": 0.9}},
    "诸葛亮": {"role": "法师", "attributes": {"法术攻击收益": 1.6, "冷却缩减收益": 1.2, "法术穿透收益": 1.1, "移速收益": 0.9}},
    "小乔": {"role": "法师", "attributes": {"法术攻击收益": 1.6, "冷却缩减收益": 1.2, "法术穿透收益": 1.2, "移速收益": 0.8}},
    "甄姬": {"role": "法师", "attributes": {"法术攻击收益": 1.5, "冷却缩减收益": 1.3, "法术穿透收益": 1.2, "移速收益": 0.7}},
    "周瑜": {"role": "法师", "attributes": {"法术攻击收益": 1.5, "冷却缩减收益": 1.3, "法术穿透收益": 1.2, "移速收益": 0.8}},
    "嬴政": {"role": "法师", "attributes": {"法术攻击收益": 1.6, "冷却缩减收益": 1.2, "法术穿透收益": 1.3, "移速收益": 0.8}},
    "上官婉儿": {"role": "法师", "attributes": {"法术攻击收益": 1.5, "冷却缩减收益": 1.4, "法术穿透收益": 1.1, "移速收益": 0.9}},
    "铠": {"role": "战士", "attributes": {"物理攻击收益": 1.4, "冷却缩减收益": 1.1, "最大生命收益": 1.0, "物理防御收益": 0.9}},
    "亚瑟": {"role": "战士", "attributes": {"物理攻击收益": 1.3, "冷却缩减收益": 1.0, "最大生命收益": 1.1, "物理防御收益": 1.0}},
    "吕布": {"role": "战士", "attributes": {"物理攻击收益": 1.5, "暴击收益": 1.2, "攻速收益": 0.9, "最大生命收益": 0.8}},
    "曹操": {"role": "战士", "attributes": {"物理攻击收益": 1.4, "冷却缩减收益": 1.1, "攻速收益": 1.1, "最大生命收益": 0.9}},
    "典韦": {"role": "战士", "attributes": {"物理攻击收益": 1.5, "冷却缩减收益": 1.0, "最大生命收益": 0.9, "物理防御收益": 0.8}},
    "赵云": {"role": "战士", "attributes": {"物理攻击收益": 1.4, "冷却缩减收益": 1.2, "最大生命收益": 1.0, "物理防御收益": 0.9}},
    "花木兰": {"role": "战士", "attributes": {"物理攻击收益": 1.5, "冷却缩减收益": 1.3, "物理防御收益": 0.9, "移速收益": 0.9}},
    "宫本武藏": {"role": "战士", "attributes": {"物理攻击收益": 1.4, "冷却缩减收益": 1.1, "攻速收益": 1.0, "最大生命收益": 0.9}},
    "达摩": {"role": "战士", "attributes": {"物理攻击收益": 1.4, "冷却缩减收益": 1.1, "最大生命收益": 1.0, "物理防御收益": 1.0}},
    "老夫子": {"role": "战士", "attributes": {"攻速收益": 1.5, "物理攻击收益": 1.3, "冷却缩减收益": 1.0, "物理防御收益": 0.9}},
    "兰陵王": {"role": "刺客", "attributes": {"物理攻击收益": 1.6, "冷却缩减收益": 1.3, "物理穿透收益": 1.3, "移速收益": 1.0}},
    "阿轲": {"role": "刺客", "attributes": {"物理攻击收益": 1.6, "暴击收益": 1.4, "冷却缩减收益": 1.1, "移速收益": 1.0}},
    "李白": {"role": "刺客", "attributes": {"物理攻击收益": 1.5, "冷却缩减收益": 1.3, "移速收益": 1.1, "攻速收益": 1.0}},
    "韩信": {"role": "刺客", "attributes": {"物理攻击收益": 1.5, "攻速收益": 1.2, "冷却缩减收益": 1.2, "移速收益": 1.1}},
    "娜可露露": {"role": "刺客", "attributes": {"物理攻击收益": 1.6, "冷却缩减收益": 1.2, "移速收益": 1.0, "物理穿透收益": 1.2}},
    "百里玄策": {"role": "刺客", "attributes": {"物理攻击收益": 1.5, "攻速收益": 1.3, "暴击收益": 1.2, "移速收益": 1.0}},
    "裴擒虎": {"role": "刺客", "attributes": {"物理攻击收益": 1.4, "攻速收益": 1.2, "冷却缩减收益": 1.1, "移速收益": 1.0}},
    "镜": {"role": "刺客", "attributes": {"物理攻击收益": 1.6, "冷却缩减收益": 1.3, "移速收益": 1.1, "攻速收益": 1.1}},
    "澜": {"role": "刺客", "attributes": {"物理攻击收益": 1.5, "冷却缩减收益": 1.3, "物理穿透收益": 1.2, "移速收益": 1.0}},
    "暃": {"role": "刺客", "attributes": {"物理攻击收益": 1.5, "冷却缩减收益": 1.2, "移速收益": 1.0, "攻速收益": 1.1}},
    "程咬金": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.3, "法术防御收益": 1.1, "冷却缩减收益": 0.9}},
    "项羽": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.4, "冷却缩减收益": 0.9, "移速收益": 0.7}},
    "廉颇": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.3, "法术防御收益": 1.2, "冷却缩减收益": 0.9}},
    "白起": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.3, "冷却缩减收益": 1.0, "法术防御收益": 1.1}},
    "刘邦": {"role": "坦克", "attributes": {"最大生命收益": 1.4, "法术防御收益": 1.2, "冷却缩减收益": 1.2, "物理防御收益": 1.1}},
    "张飞": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.2, "冷却缩减收益": 1.0, "法术防御收益": 1.1}},
    "牛魔": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.2, "法术防御收益": 1.2, "移速收益": 0.8}},
    "刘禅": {"role": "坦克", "attributes": {"最大生命收益": 1.4, "物理防御收益": 1.2, "冷却缩减收益": 1.1, "移速收益": 0.8}},
    "庄周": {"role": "坦克", "attributes": {"最大生命收益": 1.4, "法术防御收益": 1.4, "冷却缩减收益": 1.1, "移速收益": 0.8}},
    "东皇太一": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "法术防御收益": 1.3, "物理防御收益": 1.2, "冷却缩减收益": 1.0}},
    "苏烈": {"role": "坦克", "attributes": {"最大生命收益": 1.5, "物理防御收益": 1.3, "冷却缩减收益": 1.0, "物理攻击收益": 0.8}},
    "夏侯惇": {"role": "坦克", "attributes": {"最大生命收益": 1.4, "物理防御收益": 1.3, "冷却缩减收益": 1.1, "法术防御收益": 1.0}},
    "猪八戒": {"role": "坦克", "attributes": {"最大生命收益": 1.6, "物理防御收益": 1.2, "冷却缩减收益": 1.0, "法术防御收益": 1.0}},
    "蔡文姬": {"role": "辅助", "attributes": {"法术攻击收益": 1.3, "冷却缩减收益": 1.4, "最大生命收益": 1.1, "移速收益": 0.9}},
    "大乔": {"role": "辅助", "attributes": {"法术攻击收益": 1.2, "冷却缩减收益": 1.5, "移速收益": 1.0, "最大生命收益": 1.0}},
    "孙膑": {"role": "辅助", "attributes": {"法术攻击收益": 1.2, "冷却缩减收益": 1.5, "移速收益": 1.0, "最大生命收益": 1.0}},
    "太乙真人": {"role": "辅助", "attributes": {"法术攻击收益": 1.3, "冷却缩减收益": 1.4, "最大生命收益": 1.1, "物理防御收益": 0.9}},
    "鬼谷子": {"role": "辅助", "attributes": {"法术攻击收益": 1.2, "冷却缩减收益": 1.4, "移速收益": 1.1, "最大生命收益": 1.0}},
    "瑶": {"role": "辅助", "attributes": {"法术攻击收益": 1.3, "冷却缩减收益": 1.4, "最大生命收益": 1.2, "移速收益": 0.9}},
    "明世隐": {"role": "辅助", "attributes": {"法术攻击收益": 1.4, "冷却缩减收益": 1.3, "最大生命收益": 1.0, "移速收益": 0.9}},
    "鲁班大师": {"role": "辅助", "attributes": {"法术攻击收益": 1.2, "冷却缩减收益": 1.4, "最大生命收益": 1.1, "移速收益": 0.9}},
    "盾山": {"role": "辅助", "attributes": {"最大生命收益": 1.3, "物理防御收益": 1.3, "冷却缩减收益": 1.1, "移速收益": 0.8}},
    "桑启": {"role": "辅助", "attributes": {"法术攻击收益": 1.3, "冷却缩减收益": 1.4, "移速收益": 1.0, "最大生命收益": 1.0}},
    "朵莉亚": {"role": "辅助", "attributes": {"法术攻击收益": 1.2, "冷却缩减收益": 1.5, "最大生命收益": 1.0, "移速收益": 1.0}},
}

# ==================== 英雄定位属性权重矩阵 ====================
ROLE_ATTRIBUTE_WEIGHTS: Dict[str, Dict[str, float]] = {
    "射手": {"物理攻击": 1.2, "攻速": 1.8, "暴击率": 1.8, "移速": 1.0, "物理穿透": 1.0, "最大生命": 0.5, "物理防御": 0.4, "法术防御": 0.4, "冷却缩减": 0.3},
    "法师": {"法术攻击": 1.8, "冷却缩减": 1.5, "法术穿透": 1.3, "移速": 0.8, "最大生命": 0.5, "物理防御": 0.4, "法术防御": 0.6, "法力值": 0.8},
    "战士": {"物理攻击": 1.4, "冷却缩减": 1.2, "最大生命": 1.0, "物理防御": 0.9, "法术防御": 0.7, "移速": 0.9, "攻速": 0.8, "物理穿透": 0.9},
    "刺客": {"物理攻击": 1.6, "冷却缩减": 1.3, "物理穿透": 1.5, "移速": 1.1, "攻速": 0.9, "暴击率": 1.0, "最大生命": 0.4, "物理防御": 0.3, "法术防御": 0.3},
    "坦克": {"最大生命": 1.6, "物理防御": 1.5, "法术防御": 1.3, "冷却缩减": 0.9, "移速": 0.7, "物理攻击": 0.5, "法术攻击": 0.3, "攻速": 0.2},
    "辅助": {"冷却缩减": 1.5, "最大生命": 1.2, "移速": 1.0, "法术防御": 1.0, "物理防御": 0.9, "法术攻击": 0.9, "物理攻击": 0.3, "攻速": 0.2},
}


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_cache(cache_path: Path) -> Dict[str, Any]:
    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[crawler] 加载缓存失败 {cache_path}: {e}")
    return {}


def save_cache(cache_path: Path, data: Dict[str, Any]) -> None:
    ensure_data_dir()
    try:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[crawler] 保存缓存失败 {cache_path}: {e}")


def get_equipment_data(game: str) -> Dict[str, Any]:
    """获取指定游戏的装备数据，优先从缓存读取，其次内置数据。

    合并策略：缓存数据覆盖价格和基础属性，但保留内置数据中的 recipe_price
    （最底层基础合成价），因为爬虫通常无法获取准确的合成配方。
    """
    cache = load_cache(EQUIPMENT_CACHE)
    game_key = game.lower()

    cached = cache.get(game_key, {})
    builtin_data: Dict[str, Any] = {}
    if game_key in ("hok", "王者荣耀"):
        builtin_data = BUILTIN_HOK_EQUIPMENT
    elif game_key in ("lol", "英雄联盟", "league of legends"):
        builtin_data = BUILTIN_LOL_EQUIPMENT

    # 若缓存有效，进行合并
    if cached and cached.get("data"):
        merged: Dict[str, Any] = {}
        cached_data = cached["data"]

        # 先以缓存数据为基础
        for name, info in cached_data.items():
            merged[name] = dict(info)
            # 若爬虫未提供 recipe_price，尝试从内置数据补充
            if merged[name].get("recipe_price", 0) == 0:
                builtin_info = builtin_data.get(name, {})
                bp = builtin_info.get("recipe_price", 0)
                if bp > 0:
                    merged[name]["recipe_price"] = bp

        # 补充内置数据中有但缓存中没有的装备
        for name, info in builtin_data.items():
            if name not in merged:
                merged[name] = dict(info)

        source = cached.get("source", "builtin")
        version = cached.get("version", "")
        return {"source": source, "version": version, "data": merged}

    # 无缓存时直接返回内置数据
    if builtin_data:
        return {"source": "builtin", "data": builtin_data}
    return {"source": "none", "data": {}}


def get_hero_data(game: str) -> Dict[str, Any]:
    """获取指定游戏的英雄数据"""
    cache = load_cache(HERO_CACHE)
    game_key = game.lower()
    if game_key in cache and cache[game_key].get("data"):
        return cache[game_key]

    if game_key in ("hok", "王者荣耀"):
        return {"source": "builtin", "data": BUILTIN_HOK_HEROES}
    return {"source": "none", "data": {}}


def get_hero_role(game: str, hero_name: str) -> Optional[str]:
    """获取英雄定位"""
    heroes = get_hero_data(game).get("data", {})
    hero = heroes.get(hero_name)
    if hero:
        return hero.get("role")
    return None


def get_role_weights(role: str) -> Dict[str, float]:
    """获取指定定位的属性权重"""
    return ROLE_ATTRIBUTE_WEIGHTS.get(role, {})


async def _crawl_with_httpx(url: str) -> Optional[str]:
    """使用 httpx 获取页面 HTML"""
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            return resp.text
    except Exception as e:
        print(f"[crawler] httpx 请求失败 {url}: {e}")
        return None


async def _crawl_with_playwright(url: str) -> Optional[str]:
    """使用 Playwright 获取动态页面 HTML"""
    if async_playwright is None:
        print("[crawler] Playwright 未安装，跳过动态渲染")
        return None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(3000)
            html = await page.content()
            await browser.close()
            return html
    except Exception as e:
        print(f"[crawler] Playwright 请求失败 {url}: {e}")
        return None


async def _get_latest_lol_version() -> str:
    """获取最新的英雄联盟 Data Dragon 版本号"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get("https://ddragon.leagueoflegends.com/api/versions.json")
            resp.raise_for_status()
            versions = resp.json()
            if versions:
                return versions[0]
    except Exception as e:
        print(f"[crawler] 获取 LOL 版本号失败: {e}")
    return "15.1.1"  # 回退版本


async def crawl_hok_equipment() -> Dict[str, Any]:
    """爬取王者荣耀官方装备数据"""
    # 优先尝试官方 JSON 接口
    json_urls = [
        "https://pvp.qq.com/web201605/js/item.json",
        "https://game.gtimg.cn/images/yxzj/img201606/itemimg/item.json",
    ]
    for json_url in json_urls:
        try:
            print(f"[crawler] 尝试从 JSON 接口获取王者荣耀装备数据: {json_url}")
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    json_url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": "https://pvp.qq.com/web201605/item.shtml",
                    },
                )
                if resp.status_code == 200:
                    raw = resp.json()
                    equipment: Dict[str, Any] = {}
                    item_list: List[Dict[str, Any]] = []
                    if isinstance(raw, list):
                        item_list = raw
                    elif isinstance(raw, dict):
                        item_list = list(raw.values())
                    for item in item_list:
                        name = item.get("item_name") or item.get("name", "")
                        price = item.get("price", 0) or item.get("total_price", 0)
                        if name and price:
                            equipment[name] = {
                                "price": int(price),
                                "category": item.get("item_type", "未知"),
                                "attributes": {},
                                "recipe_price": int(price),  # JSON 通常不含合成路径，先回退到售价
                            }
                    if equipment:
                        print(f"[crawler] 成功从 JSON 接口获取 {len(equipment)} 件王者荣耀装备")
                        return {"source": "api", "url": json_url, "data": equipment}
        except Exception as e:
            print(f"[crawler] JSON 接口请求失败 {json_url}: {e}")

    # 回退到网页爬取
    url = "https://pvp.qq.com/web201605/item.shtml"
    print(f"[crawler] 开始爬取王者荣耀装备页面: {url}")

    html = await _crawl_with_httpx(url)
    if not html or len(html) < 5000:
        print("[crawler] httpx 获取内容过少，尝试 Playwright...")
        html = await _crawl_with_playwright(url)

    if not html:
        return {"source": "error", "error": "无法获取页面内容", "data": {}}

    if BeautifulSoup is None:
        return {"source": "error", "error": "BeautifulSoup 未安装", "data": {}}

    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        soup = BeautifulSoup(html, "html.parser")

    equipment: Dict[str, Any] = {}
    try:
        # 尝试从页面 script 标签提取 JSON 数据
        scripts = soup.find_all("script")
        for script in scripts:
            text = script.string or ""
            if not text:
                continue
            # 寻找包含 item 数据的变量
            match = re.search(r'var\s+\w*[Ii]tem\w*\s*=\s*(\[.*?\]);', text, re.DOTALL)
            if match:
                try:
                    json_text = match.group(1)
                    item_list = json.loads(json_text)
                    for item in item_list:
                        name = item.get("item_name") or item.get("name", "")
                        price = item.get("price", 0) or item.get("total_price", 0)
                        if name and price:
                            equipment[name] = {
                                "price": int(price),
                                "category": item.get("item_type", "未知"),
                                "attributes": {},
                                "recipe_price": int(price),
                            }
                except Exception:
                    pass
                if equipment:
                    break
    except Exception as e:
        print(f"[crawler] 解析页面脚本失败: {e}")

    # 如果脚本解析失败，回退到 DOM 解析
    if not equipment:
        try:
            dom_items = (
                soup.select(".item-list li")
                or soup.select(".equip-list li")
                or soup.select("[class*='item'] li")
            )
            for item in dom_items:
                name_tag = item.select_one(".item-name, .equip-name, h3, h4, .name, a")
                price_tag = item.select_one(".item-price, .equip-price, .price, span")
                if name_tag:
                    name = name_tag.get_text(strip=True)
                    price = 0
                    if price_tag:
                        price_text = price_tag.get_text(strip=True)
                        nums = re.findall(r"\d+", price_text)
                        if nums:
                            price = int(nums[0])
                    if name:
                        equipment[name] = {"price": price, "category": "未知", "attributes": {}, "recipe_price": price}
        except Exception as e:
            print(f"[crawler] 解析王者荣耀装备页面失败: {e}")

    if not equipment:
        print("[crawler] 未从页面解析到装备数据，可能页面结构已变更")
        return {"source": "crawler_empty", "url": url, "data": {}}

    print(f"[crawler] 成功爬取 {len(equipment)} 件王者荣耀装备")
    return {"source": "crawler", "url": url, "data": equipment}


async def crawl_lol_equipment() -> Dict[str, Any]:
    """爬取英雄联盟官方装备数据（优先使用 Riot Data Dragon API）"""
    version = await _get_latest_lol_version()
    url = f"https://ddragon.leagueoflegends.com/cdn/{version}/data/zh_CN/item.json"
    print(f"[crawler] 开始从 Data Dragon 获取英雄联盟装备数据: {url}")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        print(f"[crawler] Data Dragon 请求失败: {e}")
        return {"source": "error", "error": str(e), "data": {}}

    items = data.get("data", {})
    equipment: Dict[str, Any] = {}

    STAT_MAP = {
        "FlatPhysicalDamageMod": "攻击力",
        "FlatMagicDamageMod": "法术强度",
        "FlatArmorMod": "护甲",
        "FlatSpellBlockMod": "魔法抗性",
        "FlatHPPoolMod": "生命值",
        "FlatMPPoolMod": "法力值",
        "PercentAttackSpeedMod": "攻击速度",
        "PercentCritChanceMod": "暴击率",
        "PercentLifeStealMod": "生命偷取",
        "FlatMovementSpeedMod": "移动速度",
        "PercentMovementSpeedMod": "移动速度",
    }

    def get_category(tags, name):
        if "Boots" in tags:
            return "鞋子"
        if "SpellDamage" in tags and "ManaRegen" in tags:
            return "辅助"
        if "SpellDamage" in tags:
            return "法术"
        if "Damage" in tags or "CriticalStrike" in tags or "AttackSpeed" in tags or "LifeSteal" in tags or "ArmorPenetration" in tags:
            return "攻击"
        if "Armor" in tags or "SpellBlock" in tags or "Health" in tags or "HealthRegen" in tags:
            return "防御"
        if "ManaRegen" in tags or "Vision" in tags:
            return "辅助"
        if "Trinket" in tags or "Consumable" in tags:
            return "其他"
        if "Jungle" in tags:
            return "打野"
        return "其他"

    for item_id, item_info in items.items():
        maps = item_info.get("maps", {})
        if not maps.get("11", False):
            continue
        gold = item_info.get("gold", {})
        if not gold.get("purchasable", False):
            continue

        name = item_info.get("name", "").replace("<br>", "").replace("<br/>", "").strip()
        if not name:
            continue

        total_price = gold.get("total", 0)
        stats = item_info.get("stats", {})
        attributes: Dict[str, Any] = {}
        for stat_key, stat_value in stats.items():
            if stat_key in STAT_MAP:
                attr_name = STAT_MAP[stat_key]
                if stat_key.startswith("Percent"):
                    attributes[attr_name] = round(stat_value, 4)
                else:
                    attributes[attr_name] = stat_value

        tags = item_info.get("tags", [])
        category = get_category(tags, name)

        equipment[name] = {
            "price": total_price,
            "category": category,
            "attributes": attributes,
            "_from": item_info.get("from", []),
            "_id": item_id,
        }

    # 计算 recipe_price（最底层基础装备总价）
    def calc_recipe_price(item_id: str, visited: set = None) -> int:
        if visited is None:
            visited = set()
        if item_id in visited:
            return 0
        visited.add(item_id)

        item = items.get(item_id, {})
        from_list = item.get("from", [])
        if not from_list:
            return item.get("gold", {}).get("total", 0)

        total = 0
        for child_id in from_list:
            total += calc_recipe_price(child_id, visited.copy())
        return total

    for name, info in equipment.items():
        item_id = info.pop("_id")
        recipe = calc_recipe_price(item_id)
        if 0 < recipe <= info["price"]:
            info["recipe_price"] = recipe
        else:
            info["recipe_price"] = info["price"]
        info.pop("_from", None)

    print(f"[crawler] 成功从 Data Dragon 获取 {len(equipment)} 件英雄联盟装备 (版本 {version})")
    return {"source": "ddragon", "version": version, "data": equipment}


async def refresh_all_data() -> Dict[str, Any]:
    """刷新所有游戏数据，优先使用爬虫，失败时保留已有缓存或回退到内置数据"""
    ensure_data_dir()
    cache = load_cache(EQUIPMENT_CACHE)
    result: Dict[str, Any] = {"hok": False, "lol": False, "message": ""}

    hok_data = await crawl_hok_equipment()
    if hok_data.get("data"):
        cache["hok"] = hok_data
        cache["王者荣耀"] = hok_data
        result["hok"] = True
        result["message"] += f"王者荣耀装备爬取成功({len(hok_data['data'])}条); "
    else:
        result["message"] += "王者荣耀装备爬取失败(使用内置数据); "

    lol_data = await crawl_lol_equipment()
    if lol_data.get("data"):
        cache["lol"] = lol_data
        cache["英雄联盟"] = lol_data
        result["lol"] = True
        result["message"] += f"英雄联盟装备爬取成功({len(lol_data['data'])}条); "
    else:
        result["message"] += "英雄联盟装备爬取失败(使用内置数据); "

    save_cache(EQUIPMENT_CACHE, cache)
    print(f"[crawler] {result['message']}")
    return result


# ==================== 高分段共识出装数据（内置回退）====================
# 格式：{游戏: {英雄: ProBuildSet dict}}
BUILTIN_PRO_BUILDS: Dict[str, Any] = {
    "hok": {
        "安琪拉": {
            "hero_name": "安琪拉",
            "tier": "巅峰赛",
            "patch": "S36",
            "core_items": [
                {"name": "回响之杖", "pick_rate": 92.5, "win_rate": 54.3, "avg_order": 2.1},
                {"name": "日暮之流", "pick_rate": 88.7, "win_rate": 55.1, "avg_order": 3.2},
                {"name": "博学者之怒", "pick_rate": 85.4, "win_rate": 53.8, "avg_order": 4.0},
            ],
            "boots": [
                {"name": "秘法之靴", "pick_rate": 62.3, "win_rate": 52.1, "avg_order": 1.0},
                {"name": "冷静之靴", "pick_rate": 28.5, "win_rate": 51.8, "avg_order": 1.0},
            ],
            "optional_items": [
                {"name": "噬神之书", "pick_rate": 45.2, "win_rate": 53.5, "avg_order": 5.0},
                {"name": "虚无法杖", "pick_rate": 38.6, "win_rate": 54.0, "avg_order": 5.5},
                {"name": "辉月", "pick_rate": 35.1, "win_rate": 52.8, "avg_order": 5.2},
            ],
            "sample_size": 15000,
        },
        "后羿": {
            "hero_name": "后羿",
            "tier": "巅峰赛",
            "patch": "S36",
            "core_items": [
                {"name": "影刃", "pick_rate": 89.3, "win_rate": 53.5, "avg_order": 2.0},
                {"name": "无尽战刃", "pick_rate": 87.1, "win_rate": 54.2, "avg_order": 3.1},
                {"name": "破晓", "pick_rate": 82.6, "win_rate": 53.8, "avg_order": 4.5},
            ],
            "boots": [
                {"name": "急速战靴", "pick_rate": 78.5, "win_rate": 52.9, "avg_order": 1.0},
                {"name": "抵抗之靴", "pick_rate": 18.2, "win_rate": 51.5, "avg_order": 1.0},
            ],
            "optional_items": [
                {"name": "泣血之刃", "pick_rate": 55.3, "win_rate": 53.1, "avg_order": 5.0},
                {"name": "逐日之弓", "pick_rate": 32.1, "win_rate": 54.5, "avg_order": 5.5},
                {"name": "名刀·司命", "pick_rate": 28.7, "win_rate": 52.3, "avg_order": 6.0},
            ],
            "sample_size": 22000,
        },
    },
    "lol": {
        "Ahri": {
            "hero_name": "Ahri",
            "tier": "Master+",
            "patch": "15.10",
            "core_items": [
                {"name": "Malignance", "pick_rate": 78.5, "win_rate": 52.3, "avg_order": 2.5},
                {"name": "Shadowflame", "pick_rate": 72.1, "win_rate": 53.1, "avg_order": 3.8},
                {"name": "Rabadon's Deathcap", "pick_rate": 65.4, "win_rate": 54.2, "avg_order": 4.5},
            ],
            "boots": [
                {"name": "Sorcerer's Shoes", "pick_rate": 68.2, "win_rate": 52.8, "avg_order": 1.5},
                {"name": "Ionian Boots of Lucidity", "pick_rate": 25.3, "win_rate": 51.5, "avg_order": 1.5},
            ],
            "optional_items": [
                {"name": "Zhonya's Hourglass", "pick_rate": 42.1, "win_rate": 53.5, "avg_order": 5.0},
                {"name": "Void Staff", "pick_rate": 38.7, "win_rate": 52.9, "avg_order": 5.5},
                {"name": "Banshee's Veil", "pick_rate": 22.3, "win_rate": 51.8, "avg_order": 5.2},
            ],
            "sample_size": 8500,
        },
    },
}


# ==================== 英雄名称映射（中英互转）====================
LOL_HERO_NAME_MAP: Dict[str, str] = {
    "阿狸": "Ahri", "艾希": "Ashe", "安妮": "Annie", "奥瑞利安·索尔": "AurelionSol",
    "奥恩": "Ornn", "艾瑞莉娅": "Irelia", "阿卡丽": "Akali", "亚托克斯": "Aatrox",
    "亚索": "Yasuo", "永恩": "Yone", "易": "MasterYi", "伊泽瑞尔": "Ezreal",
    "金克丝": "Jinx", "凯特琳": "Caitlyn", "薇恩": "Vayne", "卢锡安": "Lucian",
    "卡莎": "Kaisa", "莎弥拉": "Samira", "泽丽": "Zeri", "德莱文": "Draven",
    "厄运小姐": "MissFortune", "霞": "Xayah", "克格莫": "KogMaw",
    "崔丝塔娜": "Tristana", "希维尔": "Sivir", "斯莫德": "Smolder",
    "赛娜": "Senna", "烬": "Jhin", "图奇": "Twitch", "韦鲁斯": "Varus",
    "奈德丽": "Nidalee", "李青": "LeeSin", "格雷福斯": "Graves",
    "佛耶戈": "Viego", "凯隐": "Kayn", "赵信": "XinZhao", "赫卡里姆": "Hecarim",
    "沃利贝尔": "Volibear", "黛安娜": "Diana", "伊芙琳": "Evelynn",
    "奇亚娜": "Qiyana", "雷恩加尔": "Rengar", "卡兹克": "Khazix",
    "塔莉垭": "Taliyah", "莉莉娅": "Lillia", "费德提克": "Fiddlesticks",
    "卑尔维斯": "Belveth", "茂凯": "Maokai", "瑟庄妮": "Sejuani",
    "阿木木": "Amumu", "拉莫斯": "Rammus", "扎克": "Zac", "斯卡纳": "Skarner",
    "雷克塞": "RekSai", "特朗德尔": "Trundle", "古拉加斯": "Gragas",
    "嘉文四世": "JarvanIV", "潘森": "Pantheon", "蔚": "Vi",
    "沃里克": "Warwick", "努努和威朗普": "Nunu", "兰博": "Rumble",
    "莫德凯撒": "Mordekaiser", "塞拉斯": "Sylas", "泰达米尔": "Tryndamere",
    "贾克斯": "Jax", "菲奥娜": "Fiora", "卡蜜尔": "Camille", "格温": "Gwen",
    "沃利贝尔": "Volibear", "纳尔": "Gnar", "克烈": "Kled", "瑟提": "Sett",
    "德莱厄斯": "Darius", "盖伦": "Garen", "墨菲特": "Malphite",
    "辛吉德": "Singed", "普朗克": "Gangplank", "艾瑞莉娅": "Irelia",
    "锐雯": "Riven", "青钢影": "Camille", "剑魔": "Aatrox",
    "凯南": "Kennen", "提莫": "Teemo", "杰斯": "Jayce", "奎因": "Quinn",
    "薇恩": "Vayne", "阿克尚": "Akshan", "卢锡安": "Lucian",
    "泽丽": "Zeri", "莎弥拉": "Samira", "尼菈": "Nilah",
    "乐芙兰": "Leblanc", "劫": "Zed", "泰隆": "Talon", "卡特琳娜": "Katarina",
    "阿卡丽": "Akali", "菲兹": "Fizz", "卡萨丁": "Kassadin",
    "艾克": "Ekko", "亚索": "Yasuo", "永恩": "Yone", "维克托": "Viktor",
    "奥瑞利安·索尔": "AurelionSol", "辛德拉": "Syndra", "佐伊": "Zoe",
    "阿狸": "Ahri", " Annie": "Annie", "莫甘娜": "Morgana", "拉克丝": "Lux",
    "婕拉": "Zyra", "卡尔玛": "Karma", "娜美": "Nami", "索拉卡": "Soraka",
    "璐璐": "Lulu", "迦娜": "Janna", "萨勒芬妮": "Seraphine",
    "米利欧": "Milio", "烈娜塔": "Renata", "芮尔": "Rell",
    "锤石": "Thresh", "布里茨": "Blitzcrank", "派克": "Pyke",
    "诺提勒斯": "Nautilus", "蕾欧娜": "Leona", "阿利斯塔": "Alistar",
    "塔里克": "Taric", "巴德": "Bard", "洛": "Rakan", "赛娜": "Senna",
    "斯维因": "Swain", "瑞兹": "Ryze", "奥莉安娜": "Orianna",
    "维迦": "Veigar", "马尔扎哈": "Malzahar", "卡萨丁": "Kassadin",
    "塔莉垭": "Taliyah", "阿兹尔": "Azir", "库奇": "Corki",
}


def _get_lol_english_name(chinese_name: str) -> str:
    """获取英雄联盟英雄的英文名"""
    return LOL_HERO_NAME_MAP.get(chinese_name, chinese_name)


# ==================== 高分段出装爬取 ====================

async def crawl_opgg_build(hero_name: str) -> Dict[str, Any]:
    """爬取 op.gg 大师+段位英雄出装数据"""
    en_name = _get_lol_english_name(hero_name)
    # op.gg build 页面 URL（使用 KR 服务器 + 大师+段位）
    url = f"https://www.op.gg/champions/{en_name}/build?region=kr&tier=master_plus"
    print(f"[pro-crawler] 开始爬取 op.gg 出装: {url}")

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            html = resp.text
    except Exception as e:
        print(f"[pro-crawler] op.gg httpx 请求失败: {e}")
        return {"source": "error", "error": str(e), "data": None}

    if BeautifulSoup is None:
        return {"source": "error", "error": "BeautifulSoup 未安装", "data": None}

    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        soup = BeautifulSoup(html, "html.parser")

    # 尝试解析 op.gg 页面结构
    # op.gg build 页面通常包含：
    # - 核心装备（core items）
    # - 鞋子（boots）
    # - 可选装备（optional items）
    build_data: Dict[str, Any] = {
        "hero_name": hero_name,
        "tier": "Master+",
        "patch": "",
        "core_items": [],
        "boots": [],
        "optional_items": [],
        "sample_size": 0,
    }

    try:
        # 尝试提取 patch 版本
        patch_tag = soup.select_one("[class*='patch'], [class*='version']")
        if patch_tag:
            patch_text = patch_tag.get_text(strip=True)
            nums = re.findall(r"\d+\.\d+", patch_text)
            if nums:
                build_data["patch"] = nums[0]

        # 解析核心装备列表（op.gg 新版页面结构）
        # 注意：op.gg 页面结构可能频繁变化，以下为常见选择器
        item_sections = soup.select("[class*='item-section'], [class*='build-section']")
        for section in item_sections:
            section_title = section.select_one("h2, h3, .title, [class*='header']")
            title_text = section_title.get_text(strip=True).lower() if section_title else ""

            items = section.select("[class*='item']")
            for item in items:
                name_tag = item.select_one("[class*='name'], img[alt]")
                rate_tag = item.select_one("[class*='rate'], [class*='pick']")
                order_tag = item.select_one("[class*='order'], [class*='sequence']")

                name = ""
                if name_tag:
                    name = name_tag.get("alt", "") or name_tag.get_text(strip=True)
                if not name:
                    continue

                pick_rate = 0.0
                if rate_tag:
                    rate_text = rate_tag.get_text(strip=True)
                    nums = re.findall(r"\d+\.?\d*", rate_text)
                    if nums:
                        pick_rate = float(nums[0])

                avg_order = 0.0
                if order_tag:
                    order_text = order_tag.get_text(strip=True)
                    nums = re.findall(r"\d+\.?\d*", order_text)
                    if nums:
                        avg_order = float(nums[0])

                item_data = {
                    "name": name,
                    "pick_rate": pick_rate,
                    "win_rate": 0.0,
                    "avg_order": avg_order,
                }

                if "boot" in title_text or "鞋子" in title_text:
                    build_data["boots"].append(item_data)
                elif "core" in title_text or "核心" in title_text or "starter" in title_text:
                    build_data["core_items"].append(item_data)
                else:
                    build_data["optional_items"].append(item_data)

        # 如果新版结构解析不到，尝试旧版结构
        if not build_data["core_items"]:
            # 尝试提取所有带 pick rate 的装备
            all_items = soup.select("[class*='item-row'], [class*='build-item']")
            for item in all_items[:10]:  # 最多取前 10 件
                name_tag = item.select_one("img[alt], [class*='item-name']")
                if not name_tag:
                    continue
                name = name_tag.get("alt", "") or name_tag.get_text(strip=True)
                if not name:
                    continue

                rate_tag = item.select_one("[class*='pick-rate'], [class*='percentage']")
                pick_rate = 0.0
                if rate_tag:
                    rate_text = rate_tag.get_text(strip=True)
                    nums = re.findall(r"\d+\.?\d*", rate_text)
                    if nums:
                        pick_rate = float(nums[0])

                build_data["core_items"].append({
                    "name": name,
                    "pick_rate": pick_rate,
                    "win_rate": 0.0,
                    "avg_order": 0.0,
                })

    except Exception as e:
        print(f"[pro-crawler] 解析 op.gg 页面失败: {e}")

    if not build_data["core_items"]:
        print("[pro-crawler] 未能从 op.gg 解析到出装数据")
        return {"source": "crawler_empty", "url": url, "data": None}

    print(f"[pro-crawler] 成功获取 {hero_name} 的 op.gg 出装数据 ({len(build_data['core_items'])} 件核心装备)")
    return {"source": "opgg", "url": url, "data": build_data}


async def crawl_hok_pro_build(hero_name: str) -> Dict[str, Any]:
    """爬取王者荣耀高分段（巅峰赛）出装数据"""
    # 尝试多个数据源
    urls = [
        f"https://pvp.qq.com/web201605/herodetail/{hero_name}.shtml",
        f"https://game.gtimg.cn/images/yxzj/img201606/heroimg/{hero_name}/{hero_name}.json",
    ]

    for url in urls:
        try:
            print(f"[pro-crawler] 尝试获取王者荣耀高分段出装: {url}")
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": "https://pvp.qq.com/web201605/herolist.shtml",
                    },
                )
                if resp.status_code == 200:
                    content_type = resp.headers.get("content-type", "")
                    if "json" in content_type:
                        data = resp.json()
                        # 解析 JSON 数据结构
                        build_data = _parse_hok_pro_json(data, hero_name)
                        if build_data:
                            return {"source": "api", "url": url, "data": build_data}
                    else:
                        html = resp.text
                        build_data = _parse_hok_pro_html(html, hero_name)
                        if build_data:
                            return {"source": "crawler", "url": url, "data": build_data}
        except Exception as e:
            print(f"[pro-crawler] 请求失败 {url}: {e}")

    print(f"[pro-crawler] 所有数据源均不可用，返回空数据")
    return {"source": "error", "error": "无法获取数据", "data": None}


def _parse_hok_pro_json(data: Dict[str, Any], hero_name: str) -> Optional[Dict[str, Any]]:
    """解析王者荣耀官方 JSON 出装数据"""
    try:
        build_data = {
            "hero_name": hero_name,
            "tier": "巅峰赛",
            "patch": "",
            "core_items": [],
            "boots": [],
            "optional_items": [],
            "sample_size": 0,
        }

        # 腾讯 JSON 数据结构通常包含 equip_list 或 skill 等字段
        equip_list = data.get("equip_list", [])
        if not equip_list:
            equip_list = data.get("data", {}).get("equip_list", [])

        for equip in equip_list:
            name = equip.get("name", "")
            if not name:
                continue
            item_data = {
                "name": name,
                "pick_rate": float(equip.get("pick_rate", 0) or 0),
                "win_rate": float(equip.get("win_rate", 0) or 0),
                "avg_order": float(equip.get("order", 0) or 0),
            }
            item_type = equip.get("type", "")
            if "shoe" in item_type.lower() or "boot" in item_type.lower() or "鞋" in name:
                build_data["boots"].append(item_data)
            elif "core" in item_type.lower() or "核心" in item_type:
                build_data["core_items"].append(item_data)
            else:
                build_data["optional_items"].append(item_data)

        if build_data["core_items"]:
            return build_data
    except Exception as e:
        print(f"[pro-crawler] 解析 JSON 失败: {e}")
    return None


def _parse_hok_pro_html(html: str, hero_name: str) -> Optional[Dict[str, Any]]:
    """解析王者荣耀网页版高分段出装数据"""
    if BeautifulSoup is None:
        return None
    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        soup = BeautifulSoup(html, "html.parser")

    build_data = {
        "hero_name": hero_name,
        "tier": "巅峰赛",
        "patch": "",
        "core_items": [],
        "boots": [],
        "optional_items": [],
        "sample_size": 0,
    }

    try:
        # 尝试从页面中提取推荐出装
        # 王者荣耀英雄详情页通常有装备推荐区域
        equip_sections = soup.select("[class*='equip'], [class*='build'], [class*='item-list']")
        for section in equip_sections:
            items = section.select("li, .item, [class*='equip-item']")
            for item in items:
                name_tag = item.select_one("img[alt], .name, [class*='equip-name']")
                if not name_tag:
                    continue
                name = name_tag.get("alt", "") or name_tag.get_text(strip=True)
                if not name:
                    continue

                rate_tag = item.select_one("[class*='rate'], [class*='percentage']")
                pick_rate = 0.0
                if rate_tag:
                    rate_text = rate_tag.get_text(strip=True)
                    nums = re.findall(r"\d+\.?\d*", rate_text)
                    if nums:
                        pick_rate = float(nums[0])

                build_data["core_items"].append({
                    "name": name,
                    "pick_rate": pick_rate,
                    "win_rate": 0.0,
                    "avg_order": 0.0,
                })

        if build_data["core_items"]:
            return build_data
    except Exception as e:
        print(f"[pro-crawler] 解析 HTML 失败: {e}")
    return None


def get_pro_build(game: str, hero_name: str) -> Dict[str, Any]:
    """获取指定英雄的高分段共识出装。

    优先顺序：
    1. 本地缓存
    2. 内置回退数据
    3. 返回空（提示用户手动刷新）
    """
    cache = load_cache(PRO_BUILD_CACHE)
    game_key = game.lower()
    hero_key = hero_name.strip()

    # 1. 检查本地缓存
    if game_key in cache and hero_key in cache[game_key]:
        cached = cache[game_key][hero_key]
        print(f"[pro-crawler] 从缓存获取 {hero_name} 的高分段出装")
        return {"source": "cache", "data": cached}

    # 2. 回退到内置数据
    builtin_game = "hok" if game_key in ("hok", "王者荣耀") else "lol" if game_key in ("lol", "英雄联盟") else ""
    if builtin_game and hero_key in BUILTIN_PRO_BUILDS.get(builtin_game, {}):
        print(f"[pro-crawler] 使用内置高分段出装数据: {hero_name}")
        return {"source": "builtin", "data": BUILTIN_PRO_BUILDS[builtin_game][hero_key]}

    print(f"[pro-crawler] 未找到 {hero_name} 的高分段出装数据")
    return {"source": "none", "data": None}


async def refresh_pro_build(game: str, hero_name: str) -> Dict[str, Any]:
    """刷新指定英雄的高分段出装数据"""
    game_key = game.lower()
    cache = load_cache(PRO_BUILD_CACHE)

    if game_key not in cache:
        cache[game_key] = {}

    if game_key in ("hok", "王者荣耀"):
        result = await crawl_hok_pro_build(hero_name)
    elif game_key in ("lol", "英雄联盟"):
        result = await crawl_opgg_build(hero_name)
    else:
        return {"success": False, "message": f"不支持的游戏: {game}"}

    if result.get("data"):
        cache[game_key][hero_name] = result["data"]
        save_cache(PRO_BUILD_CACHE, cache)
        return {"success": True, "message": f"成功刷新 {hero_name} 的高分段出装", "source": result.get("source", "")}
    else:
        return {"success": False, "message": f"刷新失败: {result.get('error', '未知错误')}"}


async def refresh_all_pro_builds(game: str, hero_names: List[str]) -> Dict[str, Any]:
    """批量刷新多个英雄的高分段出装"""
    success_count = 0
    failed_count = 0
    messages: List[str] = []

    for hero_name in hero_names:
        result = await refresh_pro_build(game, hero_name)
        if result["success"]:
            success_count += 1
        else:
            failed_count += 1
            messages.append(f"{hero_name}: {result['message']}")

    return {
        "success": success_count > 0,
        "success_count": success_count,
        "failed_count": failed_count,
        "message": f"成功 {success_count} 个，失败 {failed_count} 个",
        "details": messages,
    }


def init_data_on_startup() -> None:
    """启动时初始化数据：如果缓存不存在，创建空缓存（后续由手动刷新填充）"""
    ensure_data_dir()
    if not EQUIPMENT_CACHE.exists():
        save_cache(EQUIPMENT_CACHE, {})
    if not HERO_CACHE.exists():
        save_cache(HERO_CACHE, {})
    if not PRO_BUILD_CACHE.exists():
        save_cache(PRO_BUILD_CACHE, {})
    print("[crawler] 数据缓存目录已就绪")
