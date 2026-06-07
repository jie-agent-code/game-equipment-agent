import os
import json
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import settings
from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from agents.equipment_analyst import EquipmentAnalyst
from agents.price_evaluator import PriceEvaluator
from agents.comparison_advisor import ComparisonAdvisor
from agents.build_advisor import BuildAdvisor
from tools.crawler import init_data_on_startup, refresh_all_data, refresh_pro_build


class SessionManager:
    def __init__(self):
        self.sessions: dict = {}
        self.llm = LLMClient()

    def get_or_create(self, session_id: str):
        if session_id not in self.sessions:
            stm = ShortTermMemory()
            self.sessions[session_id] = {
                "stm": stm,
                "agents": {
                    "analyst": EquipmentAnalyst(self.llm, stm),
                    "evaluator": PriceEvaluator(self.llm, stm),
                    "comparison": ComparisonAdvisor(self.llm, stm),
                    "build": BuildAdvisor(self.llm, stm),
                },
            }
        return self.sessions[session_id]


class AgentRouter:
    KEYWORDS = {
        "evaluator": ["价格", "多少钱", "估值", "评估", "值多少", "估价", "报价"],
        "comparison": ["对比", "性价比", "比较", "哪个好", "二选一", "三选一", "选哪个"],
        "build": ["出装", "配装", "搭配", "套路", "六神装", "装备推荐"],
    }

    def route(self, text: str, preferred: str = None) -> str:
        if preferred in ("analyst", "evaluator", "comparison", "build"):
            return preferred
        text_lower = text.lower()
        for agent_type, keywords in self.KEYWORDS.items():
            if any(k in text_lower for k in keywords):
                return agent_type
        return "analyst"


session_manager = SessionManager()
agent_router = AgentRouter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_data_on_startup()
    print("[startup] 正在自动刷新官方装备数据，请稍候...")
    result = await refresh_all_data()
    print(f"[startup] 数据刷新结果: {result['message']}")
    yield


app = FastAPI(title="Game Equipment Agent", lifespan=lifespan)

frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/")
async def root():
    return FileResponse(os.path.join(frontend_dir, "index.html"))


@app.post("/api/refresh-data")
async def refresh_data():
    """手动触发爬虫刷新官方装备数据"""
    result = await refresh_all_data()
    return {"success": True, "result": result}


@app.post("/api/refresh-pro-builds")
async def refresh_pro_builds(game: str = "", hero_name: str = ""):
    """手动触发刷新高分段共识出装数据

    参数：
    - game: 游戏名称，如 hok / 王者荣耀 / lol / 英雄联盟
    - hero_name: 英雄名称，如 安琪拉 / Ahri

    若只传 game 不传 hero_name，则返回该游戏支持的英雄列表。
    """
    if not game:
        return {"success": False, "message": "缺少 game 参数"}

    game_key = game.lower()
    if game_key in ("hok", "王者荣耀"):
        builtin = "hok"
    elif game_key in ("lol", "英雄联盟"):
        builtin = "lol"
    else:
        return {"success": False, "message": f"不支持的游戏: {game}"}

    # 如果未指定英雄，返回支持列表
    if not hero_name:
        from tools.crawler import BUILTIN_PRO_BUILDS
        heroes = list(BUILTIN_PRO_BUILDS.get(builtin, {}).keys())
        return {
            "success": True,
            "message": f"{game} 支持以下英雄的高分段出装刷新",
            "heroes": heroes,
        }

    result = await refresh_pro_build(game, hero_name)
    return {"success": result["success"], "message": result["message"]}


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()
    session = session_manager.get_or_create(session_id)

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = payload.get("type", "chat")
            agent_type = payload.get("agent_type")

            if msg_type == "chat":
                user_text = payload.get("text", "")
            elif msg_type == "equipment":
                data = payload.get("data", {})
                user_text = (
                    f"请分析以下装备信息：\n"
                    f"游戏：{data.get('game', '')}\n"
                    f"装备名称：{data.get('name', '')}\n"
                    f"品质：{data.get('quality', '')}\n"
                    f"等级：{data.get('level', '')}\n"
                    f"类别：{data.get('category', '')}\n"
                    f"属性：{data.get('attributes', '')}\n"
                    f"描述：{data.get('description', '')}"
                )
            else:
                await websocket.send_json({"type": "error", "message": "Unknown message type"})
                continue

            selected = agent_router.route(user_text, preferred=agent_type)
            agent = session["agents"][selected]

            await websocket.send_json({"type": "agent_start", "agent": agent.name})

            try:
                reply = await agent.run(user_text)
            except Exception as e:
                reply = f"【系统错误】{str(e)}"

            # 模拟流式输出
            chunk_size = 2
            for i in range(0, len(reply), chunk_size):
                chunk = reply[i : i + chunk_size]
                await websocket.send_json({"type": "token", "content": chunk})
                await asyncio.sleep(0.02)

            await websocket.send_json({"type": "agent_end", "agent": agent.name})

    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)
