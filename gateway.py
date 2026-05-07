import os
import httpx
from abc import ABC, abstractmethod
from dotenv import load_dotenv
load_dotenv()

class MessageProvider(ABC):
    @abstractmethod
    async def send(self, chat_id: str, text: str, buttons: list[dict] | None = None) -> dict: ...

class TelegramProvider(MessageProvider):
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.base = f"https://api.telegram.org/bot{self.token}"

    async def send(self, chat_id: str, text: str, buttons: list[dict] | None = None) -> dict:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }
        if buttons:
            payload["reply_markup"] = {
                "inline_keyboard": [[{"text": b["text"], "callback_data": b["callback_data"]} for b in buttons]]
            }
            
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(f"{self.base}/sendMessage", json=payload)
            return {"ok": res.status_code == 200, "data": res.json()}

def get_provider() -> MessageProvider:
    return TelegramProvider()
