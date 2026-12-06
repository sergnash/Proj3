import json
import logging
import os
import time
from collections import OrderedDict

import aiohttp
from dotenv import load_dotenv
from vkbottle import Bot
from vkbottle.bot import Message
from vkbottle.dispatch.rules.base import ChatActionRule

load_dotenv()

VK_TOKEN = os.getenv("VK_TOKEN")
PROXYAPI_KEY = os.getenv("PROXYAPI_KEY")

if not VK_TOKEN or not PROXYAPI_KEY:
    raise SystemExit("Заполните VK_TOKEN и PROXYAPI_KEY в .env (см. .env.example)")

PROXYAPI_URL = "https://api.proxyapi.ru/v1/chat/completions"
AI_MODEL = "openai/gpt-4.1-mini"
SYSTEM_PROMPT = (
    "Ты — полезный и дружелюбный AI-помощник внутри ВКонтакте. "
    "Отвечай на русском языке, кратко и по делу."
)
MAX_HISTORY = 10
MAX_PEERS = 500
HISTORY_FILE = "history.json"
REPLY_COOLDOWN = 3.0
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("vkbot")

bot = Bot(token=VK_TOKEN)

history: OrderedDict[int, list[dict[str, str]]] = OrderedDict()
last_reply_at: OrderedDict[int, float] = OrderedDict()


def load_history() -> None:
    try:
        with open(HISTORY_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        for peer, messages in raw.items():
            history[int(peer)] = messages
    except FileNotFoundError:
        return
    except Exception:
        logger.exception("Не удалось загрузить историю из %s", HISTORY_FILE)


def save_history() -> None:
    try:
        tmp_path = HISTORY_FILE + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in history.items()}, f, ensure_ascii=False)
        os.replace(tmp_path, HISTORY_FILE)
    except Exception:
        logger.exception("Не удалось сохранить историю в %s", HISTORY_FILE)


def remember_reply_time(peer_id: int) -> None:
    last_reply_at[peer_id] = time.monotonic()
    last_reply_at.move_to_end(peer_id)
    while len(last_reply_at) > MAX_PEERS:
        last_reply_at.popitem(last=False)


async def ask_ai(peer_id: int, user_text: str) -> str:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history.get(peer_id, []))
    messages.append({"role": "user", "content": user_text})

    payload = {
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1024,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {PROXYAPI_KEY}",
    }

    async with aiohttp.ClientSession(timeout=REQUEST_TIMEOUT) as session:
        async with session.post(PROXYAPI_URL, json=payload, headers=headers) as resp:
            body = await resp.text()

    try:
        data = json.loads(body)
    except ValueError:
        raise RuntimeError(f"Не-JSON ответ ProxyAPI (HTTP {resp.status}): {body[:200]}")

    if resp.status != 200:
        error = data.get("error") if isinstance(data, dict) else None
        if isinstance(error, dict):
            detail = error.get("message") or str(error)
        elif isinstance(error, str):
            detail = error
        else:
            detail = str(data)[:200]
        raise RuntimeError(f"ProxyAPI HTTP {resp.status}: {detail}")

    choices = data.get("choices") if isinstance(data, dict) else None
    if not choices or not isinstance(choices[0], dict):
        raise RuntimeError(f"Ответ ProxyAPI без choices: {str(data)[:200]}")
    message_obj = choices[0].get("message")
    reply = message_obj.get("content") if isinstance(message_obj, dict) else None
    if not isinstance(reply, str) or not reply:
        raise RuntimeError(f"Пустой ответ модели: {str(data)[:200]}")

    hist = history.setdefault(peer_id, [])
    hist.append({"role": "user", "content": user_text})
    hist.append({"role": "assistant", "content": reply})
    if len(hist) > MAX_HISTORY * 2:
        del hist[:-MAX_HISTORY * 2]
    history.move_to_end(peer_id)
    while len(history) > MAX_PEERS:
        history.popitem(last=False)
    save_history()

    return reply


@bot.on.message(
    ChatActionRule(["chat_invite_user", "chat_invite_user_by_link"])
)
async def welcome_new_user(message: Message):
    assert message.action is not None
    user_id = message.action.member_id
    if user_id is None or user_id < 0:
        return
    users = await bot.api.users.get(user_id)
    name = f"{users[0].first_name} {users[0].last_name}".strip()
    await message.answer(
        f"Привет, {name}! Рад видеть тебя в беседе. "
        "Напиши мне что-нибудь — я AI-помощник и постараюсь ответить."
    )


@bot.on.message(func=lambda m: bool(m.text and m.text.strip()))
async def ai_reply(message: Message):
    now = time.monotonic()
    last = last_reply_at.get(message.peer_id)
    if last is not None and now - last < REPLY_COOLDOWN:
        logger.info("Rate limit: пропущено сообщение в peer_id=%s", message.peer_id)
        return
    remember_reply_time(message.peer_id)
    try:
        reply = await ask_ai(message.peer_id, message.text)
    except Exception:
        logger.exception("Ошибка AI для peer_id=%s", message.peer_id)
        await message.answer("Не удалось получить ответ от AI. Попробуйте позже.")
        return
    await message.answer(reply)


if __name__ == "__main__":
    load_history()
    bot.run_forever()
