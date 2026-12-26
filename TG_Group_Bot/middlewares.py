"""Проверка прав администратора и обработка ошибок хранилища."""

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from database import DatabaseError

logger = logging.getLogger(__name__)
Handler = Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]]


class AdminMiddleware(BaseMiddleware):
    """Разрешать обработчики административного роутера только владельцу бота."""

    def __init__(self, admin_id: int) -> None:
        """Запомнить Telegram ID администратора из конфигурации."""
        self.admin_id = admin_id

    async def __call__(self, handler: Handler, event: TelegramObject, data: Dict[str, Any]) -> Any:
        """Проверить автора команды или callback перед вызовом обработчика."""
        user = getattr(event, "from_user", None)
        if user is None or user.id != self.admin_id:
            if isinstance(event, CallbackQuery):
                await event.answer("Доступ разрешён только администратору.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("⛔ Эта команда доступна только администратору.")
            return None
        return await handler(event, data)


class DatabaseErrorMiddleware(BaseMiddleware):
    """Перехватывать ошибки SQLite и сохранять подробности только в журнале."""

    async def __call__(self, handler: Handler, event: TelegramObject, data: Dict[str, Any]) -> Any:
        """Выполнить обработчик, при сбое БД отправить понятное сообщение."""
        try:
            return await handler(event, data)
        except DatabaseError:
            logger.exception("Ошибка SQLite при обработке события")
            text = "Не удалось обратиться к базе данных. Попробуйте ещё раз немного позже."
            if isinstance(event, CallbackQuery):
                await event.answer(text, show_alert=True)
            elif isinstance(event, Message):
                await event.answer(text)
            return None
