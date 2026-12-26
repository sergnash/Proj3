"""Точка входа: настройка SQLite, маршрутизаторов и long polling Telegram."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError, TelegramRetryAfter, TelegramUnauthorizedError
from aiogram.filters import ExceptionTypeFilter
from aiogram.utils.token import TokenValidationError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.strategy import FSMStrategy
from aiogram.types import BotCommand, ErrorEvent
from aiohttp_socks import ProxyConnectionError, ProxyError, ProxyTimeoutError

from config import load_config
from database import DatabaseError, configure_database, init_db
from handlers import admin, common
from middlewares import AdminMiddleware, DatabaseErrorMiddleware

logger = logging.getLogger(__name__)


def create_session(proxy_url: str | None) -> AiohttpSession:
    """Создать сессию; для прокси не переиспользовать потенциально закрытые сокеты."""
    session = AiohttpSession(proxy=proxy_url)
    if proxy_url:
        # aiogram передаёт эти параметры TCPConnector/ProxyConnector при создании.
        session._connector_init["force_close"] = True
    return session


async def handle_network_error(event: ErrorEvent) -> bool:
    """Обработать сетевой сбой ответа, не повторяя уже выполненные изменения БД."""
    logger.warning(
        "Не удалось завершить обработку обновления %s из-за сбоя сети/прокси (%s). "
        "Изменения могли сохраниться в БД. Проверьте /list перед повторным добавлением.",
        event.update.update_id, type(event.exception).__name__,
    )
    return True


async def prepare_telegram(bot: Bot, commands: list[BotCommand]) -> None:
    """Дождаться Telegram при сетевом сбое и зарегистрировать меню команд."""
    delay = 2
    while True:
        try:
            # Кэшируем getMe: polling использует bot.me() при запуске.
            await bot.me()
            await bot.set_my_commands(commands, request_timeout=20)
            return
        except (TelegramNetworkError, ProxyConnectionError, ProxyTimeoutError, ProxyError):
            logger.warning(
                "Telegram API недоступен или не ответил вовремя. "
                "Проверьте интернет/VPN. Повтор через %s с. Остановка: Ctrl+C.", delay,
            )
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)
        except TelegramRetryAfter as error:
            logger.warning("Telegram ограничил частоту запросов. Повтор через %s с.", error.retry_after)
            await asyncio.sleep(error.retry_after)


async def main() -> None:
    """Проверить настройки и запустить бота; пример запуска: python main.py."""
    config = load_config()
    configure_database(config.database_path)
    await init_db()
    session = create_session(config.proxy_url)
    bot = Bot(token=config.bot_token, session=session)
    if config.proxy_url:
        logger.info("Подключение к Telegram через настроенный прокси.")
    # Состояние ввода изолировано для каждого участника и каждой темы группы.
    dispatcher = Dispatcher(storage=MemoryStorage(), fsm_strategy=FSMStrategy.USER_IN_TOPIC)
    dispatcher.errors.register(
        handle_network_error,
        ExceptionTypeFilter(TelegramNetworkError, ProxyConnectionError, ProxyTimeoutError, ProxyError),
    )
    dispatcher.message.outer_middleware(DatabaseErrorMiddleware())
    dispatcher.callback_query.outer_middleware(DatabaseErrorMiddleware())
    admin.router.message.middleware(AdminMiddleware(config.admin_id))
    admin.router.callback_query.middleware(AdminMiddleware(config.admin_id))
    dispatcher.include_routers(admin.router, common.router)
    commands = [
        BotCommand(command="start", description="Инструкция"),
        BotCommand(command="add", description="Добавить заметку"),
        BotCommand(command="list", description="Все заметки команды"),
        BotCommand(command="list_csv", description="Экспорт в CSV"),
        BotCommand(command="cancel", description="Отменить ввод"),
    ]
    try:
        await prepare_telegram(bot, commands)
        await dispatcher.start_polling(
            bot, admin_id=config.admin_id, close_bot_session=False, polling_timeout=10,
        )
    finally:
        await bot.session.close()
        await dispatcher.storage.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        asyncio.run(main())
    except (ValueError, TokenValidationError, DatabaseError) as error:
        logging.getLogger(__name__).error("Ошибка запуска: %s", error)
        raise SystemExit(1)
    except TelegramUnauthorizedError:
        logger.error("Telegram отклонил токен. Проверьте BOT_TOKEN в .env.")
        raise SystemExit(1)
    except (KeyboardInterrupt, SystemExit):
        pass
