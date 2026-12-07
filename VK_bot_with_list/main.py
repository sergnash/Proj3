from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from vkbottle import API, AiohttpClient, Bot, Keyboard, VKAPIError
from vkbottle.bot import Message
from vkbottle.dispatch.rules.base import PayloadRule, TextRule

import config
import messages
from catalog import SERVICES, Service
from keyboards import (
    PAYLOAD_BACK,
    PAYLOAD_CONTACT,
    PAYLOAD_MENU,
    PAYLOAD_PRICE,
    PAYLOAD_SERVICES,
    PAYLOAD_START,
    main_menu,
    price_keyboard,
    service_nav,
    service_payload,
    services_menu,
)

logger = logging.getLogger("vk_bot")


class ProxyAiohttpClient(AiohttpClient):
    """Aiohttp-клиент, отправляющий все запросы через HTTP(S)-прокси."""

    def __init__(self, proxy_url: str) -> None:
        self.proxy_url = proxy_url
        super().__init__()

    @asynccontextmanager
    async def request(
        self,
        url: str,
        method: str = "GET",
        data: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[Any]:
        kwargs.setdefault("proxy", self.proxy_url)
        async with super().request(url, method, data, **kwargs) as response:
            yield response


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )


def build_bot() -> Bot:
    if config.VK_PROXY_URL:
        proxy_url = config.VK_PROXY_URL
        if "://" not in proxy_url:
            proxy_url = f"http://{proxy_url}"
        api = API(token=config.VK_TOKEN, http_client=ProxyAiohttpClient(proxy_url))
    else:
        api = API(token=config.VK_TOKEN)
    return Bot(api=api)


async def _send(message: Message, text: str, keyboard: Keyboard) -> None:
    logger.info(
        "Входящее сообщение: peer_id=%s from_id=%s text=%r",
        message.peer_id,
        message.from_id,
        message.text,
    )
    try:
        await message.ctx_api.messages.send(
            peer_id=message.peer_id,
            message=text,
            keyboard=keyboard.get_json(),
            random_id=random.randint(0, 2**31 - 1),
        )
    except VKAPIError as exc:
        if exc.code == 912:
            logger.error(
                "VK отклонил сообщение с клавиатурой (912). Включите «Возможности ботов»: "
                "Управление → Сообщения → Настройки для бота → Возможности ботов."
            )
            return
        raise


def _service_handler(service: Service):
    async def handler(message: Message) -> None:
        await _send(message, messages.format_service(service), service_nav())

    return handler


def register_handlers(bot: Bot) -> None:
    @bot.on.message(TextRule(["/start", "/начать", "/привет"], ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_START))
    async def show_main_menu(message: Message) -> None:
        await _send(message, messages.WELCOME_TEXT, main_menu())

    @bot.on.message(TextRule(["/помощь", "/help"], ignore_case=True))
    async def show_help(message: Message) -> None:
        await _send(message, messages.HELP_TEXT, main_menu())

    @bot.on.message(TextRule([messages.BTN_SERVICES, "/услуги"], ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_SERVICES))
    async def show_services(message: Message) -> None:
        await _send(message, messages.SERVICES_PROMPT, services_menu())

    for service in SERVICES.values():
        bot.on.message(PayloadRule(service_payload(service.id)))(
            _service_handler(service)
        )

    @bot.on.message(TextRule([messages.BTN_PRICE, "/прайс"], ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_PRICE))
    async def show_price(message: Message) -> None:
        await _send(message, messages.format_price_list(), price_keyboard())

    @bot.on.message(TextRule(messages.BTN_CONTACT, ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_CONTACT))
    async def show_contact(message: Message) -> None:
        await _send(message, messages.CONTACT_TEXT, main_menu())

    @bot.on.message(TextRule(messages.BTN_MENU, ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_MENU))
    async def show_menu(message: Message) -> None:
        await _send(message, messages.WELCOME_TEXT, main_menu())

    @bot.on.message(TextRule(messages.BTN_BACK, ignore_case=True))
    @bot.on.message(PayloadRule(PAYLOAD_BACK))
    async def show_back(message: Message) -> None:
        await _send(message, messages.SERVICES_PROMPT, services_menu())

    @bot.on.message()
    async def fallback(message: Message) -> None:
        await _send(message, messages.FALLBACK_TEXT, main_menu())


async def _poll_forever(bot: Bot) -> None:
    polling = bot.polling
    pending: set[asyncio.Task[Any]] = set()

    def _on_done(task: asyncio.Task[Any]) -> None:
        pending.discard(task)
        if not task.cancelled() and task.exception() is not None:
            logger.error("Ошибка обработки события: %s", task.exception())

    async for event in polling.listen():
        for update in event.get("updates", []):
            task = asyncio.create_task(bot.process_event(update, polling.api))
            pending.add(task)
            task.add_done_callback(_on_done)


async def _run_polling_with_retries(bot: Bot) -> None:
    delay = 1.0
    while True:
        try:
            await _poll_forever(bot)
            logger.warning("Long Poll завершился, перезапуск через %.0f с", delay)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error(
                "Ошибка Long Poll (%s): %s. Перезапуск через %.0f с",
                type(exc).__name__,
                exc,
                delay,
            )

        await asyncio.sleep(delay)
        delay = min(delay * 2, 60.0)


def main() -> None:
    configure_logging()

    if not config.VK_TOKEN:
        logger.critical(
            "Переменная окружения VK_TOKEN не задана. "
            "Создайте файл .env по образцу .env.example и укажите токен сообщества."
        )
        raise SystemExit(1)

    bot = build_bot()
    register_handlers(bot)

    logger.info(
        "Запуск VK-бота «Наш детейлинг» (прокси: %s)",
        "используется" if config.VK_PROXY_URL else "не используется",
    )

    try:
        asyncio.run(_run_polling_with_retries(bot))
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем.")


if __name__ == "__main__":
    main()
