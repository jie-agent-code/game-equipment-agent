import json
from typing import Any, Callable, Dict, List, Optional

from llm.llm_client import LLMClient
from memory.short_term_memory import ShortTermMemory
from memory.long_term_memory import LongTermMemory


class BaseAgent:
    def __init__(
        self,
        llm_client: LLMClient,
        short_term_memory: ShortTermMemory,
        long_term_memory: Optional[LongTermMemory] = None,
    ):
        self.llm = llm_client
        self.stm = short_term_memory
        self.ltm = long_term_memory
        self.name: str = "BaseAgent"
        self.system_prompt: str = "You are a helpful assistant."
        self.tools: List[Dict[str, Any]] = []
        self.tool_map: Dict[str, Callable] = {}

    def _build_messages(self, user_input: str) -> List[Dict[str, str]]:
        # 检索长期记忆（若已启用）
        system_msg = self.system_prompt
        if self.ltm is not None:
            memories = self.ltm.search(user_input, top_k=3)
            memory_text = "\n".join([f"- {m['text']}" for m in memories])
            if memory_text:
                system_msg += f"\n\n【相关历史记忆】\n{memory_text}"

        messages = [{"role": "system", "content": system_msg}]

        # 加入短期记忆上下文
        for entry in self.stm.get_context():
            msg = {"role": entry["role"], "content": entry["content"]}
            if "tool_calls" in entry:
                msg["tool_calls"] = entry["tool_calls"]
            if "tool_call_id" in entry:
                msg["tool_call_id"] = entry["tool_call_id"]
                msg["name"] = entry.get("name", "")
            messages.append(msg)

        # 加入当前用户输入
        messages.append({"role": "user", "content": user_input})
        return messages

    async def run(self, user_input: str) -> str:
        try:
            messages = self._build_messages(user_input)
            response = await self.llm.chat(
                messages=messages,
                tools=self.tools if self.tools else None,
            )

            choice = response.choices[0]
            finish_reason = choice.finish_reason
            assistant_message = choice.message

            # 处理工具调用
            if finish_reason == "tool_calls" and assistant_message.tool_calls:
                tool_calls = assistant_message.tool_calls
                # 记录 assistant 的工具调用请求
                tc_list = []
                for tc in tool_calls:
                    tc_list.append({
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    })
                self.stm.add(
                    "assistant",
                    assistant_message.content or "",
                    tool_calls=tc_list,
                )

                # 执行工具并构造结果消息
                tool_results = []
                for tc in tool_calls:
                    func_name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        args = {}
                    if func_name in self.tool_map:
                        try:
                            result = self.tool_map[func_name](**args)
                        except Exception as e:
                            result = {"error": str(e)}
                    else:
                        result = {"error": f"Tool {func_name} not found."}
                    tool_results.append(
                        self.llm.build_tool_result_message(tc.id, func_name, result)
                    )
                    self.stm.add(
                        "tool",
                        json.dumps(result, ensure_ascii=False),
                        tool_call_id=tc.id,
                        name=func_name,
                    )

                # 再次请求 LLM
                messages.append({
                    "role": "assistant",
                    "content": assistant_message.content or "",
                    "tool_calls": tc_list,
                })
                messages.extend(tool_results)

                final_response = await self.llm.chat(messages=messages)
                content = final_response.choices[0].message.content or ""
            else:
                content = assistant_message.content or ""

            self.stm.add("user", user_input)
            self.stm.add("assistant", content)
            if self.ltm is not None:
                self.ltm.store(
                    text=f"{self.name}: {content}",
                    metadata={"agent": self.name, "role": "assistant"},
                )
            return content
        except RuntimeError as e:
            return (
                f"【网络连接异常】无法连接到 AI 服务，错误详情：{e}\n"
                "请检查：1) 网络连接是否正常；2) API Key 是否配置正确；3) 若在中国大陆，可能需要开启网络代理。"
            )
        except Exception as e:
            return f"【系统错误】{type(e).__name__}: {e}"

