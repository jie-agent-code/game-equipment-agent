import os
import json
import asyncio
import hashlib
import time
from typing import AsyncIterator, List, Dict, Any, Optional
import httpx
from openai import AsyncOpenAI, APIError

from config import settings


def _make_http_client():
    timeout = httpx.Timeout(
        connect=30.0,
        read=180.0,
        write=30.0,
        pool=30.0,
    )
    return httpx.AsyncClient(
        timeout=timeout,
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
    )


class LLMClient:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        if self.provider == "deepseek":
            if not settings.DEEPSEEK_API_KEY:
                raise ValueError(
                    "LLM_PROVIDER=deepseek 但 DEEPSEEK_API_KEY 未配置。"
                    "请在项目根目录创建 .env 文件并设置 DEEPSEEK_API_KEY=sk-xxx"
                )
            self.client = AsyncOpenAI(
                api_key=settings.DEEPSEEK_API_KEY,
                base_url=settings.DEEPSEEK_BASE_URL,
                http_client=_make_http_client(),
            )
            self.model = settings.DEEPSEEK_MODEL
        elif self.provider == "ollama":
            self.client = AsyncOpenAI(
                api_key="ollama",
                base_url=f"{settings.OLLAMA_BASE_URL}/v1",
                http_client=_make_http_client(),
            )
            self.model = settings.OLLAMA_MODEL
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

        # 进程级内存缓存：重启/关闭后端即清空，纯工具 Agent 不保留长期记忆
        self._cache: Dict[str, Any] = {}
        self._cache_ttl: int = getattr(settings, 'LLM_CACHE_TTL', 300)
        self._cache_hits: int = 0
        self._cache_misses: int = 0

    def _make_cache_key(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools or [],
        }
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        return hashlib.md5(text.encode()).hexdigest()

    def _get_cached(self, key: str) -> Any:
        if key not in self._cache:
            return None
        expires_at, data = self._cache[key]
        if time.time() > expires_at:
            del self._cache[key]
            return None
        self._cache_hits += 1
        print(f"[LLM CACHE] 命中缓存 (累计命中 {self._cache_hits} 次, 未命中 {self._cache_misses} 次)")
        return data

    def _set_cached(self, key: str, data: Any) -> None:
        self._cache[key] = (time.time() + self._cache_ttl, data)
        self._cache_misses += 1

    async def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
    ) -> Any:
        kwargs = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "temperature": 0,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        cache_key = self._make_cache_key(messages, tools)
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        last_error = None
        for attempt in range(1, 4):
            try:
                response = await self.client.chat.completions.create(**kwargs)
                self._set_cached(cache_key, response)
                return response
            except (APIError, httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt < 3:
                    wait = attempt * 2
                    print(f"[WARN] LLM 调用超时/连接失败，第 {attempt} 次重试，等待 {wait}s...")
                    await asyncio.sleep(wait)
                else:
                    break
        raise RuntimeError(
            f"LLM 调用失败，已重试 3 次仍无法连接。"
            f"错误: {type(last_error).__name__}: {last_error}"
        )

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
    ) -> AsyncIterator[str]:
        cache_key = self._make_cache_key(messages)
        cached = self._get_cached(cache_key)
        if cached is not None:
            for chunk in cached:
                yield chunk
            return

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
            temperature=0,
        )
        buffer: List[str] = []
        async for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                buffer.append(delta)
                yield delta
        self._set_cached(cache_key, buffer)

    def build_tool_result_message(
        self, tool_call_id: str, name: str, result: Any
    ) -> Dict[str, Any]:
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": name,
            "content": json.dumps(result, ensure_ascii=False),
        }
