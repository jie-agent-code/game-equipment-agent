from collections import deque
from typing import List, Dict, Any

from config import settings


class ShortTermMemory:
    def __init__(self, max_size: int = None):
        self.max_size = max_size or settings.SHORT_TERM_MEMORY_SIZE
        self.messages: deque = deque(maxlen=self.max_size * 2)

    def add(self, role: str, content: str, **kwargs):
        entry: Dict[str, Any] = {"role": role, "content": content}
        entry.update(kwargs)
        self.messages.append(entry)

    def get_context(self) -> List[Dict[str, Any]]:
        return list(self.messages)

    def clear(self):
        self.messages.clear()
