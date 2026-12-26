"""Проверки хранения и обработки событий без настоящего Telegram API."""

import csv
import importlib
import io
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramNetworkError
from aiogram.methods import SetMyCommands
from aiogram.types import CallbackQuery, Chat, Message, Update, User

import database as db
from config import validate_proxy_url
from handlers import admin, common
from middlewares import AdminMiddleware, DatabaseErrorMiddleware
from main import create_session, handle_network_error, prepare_telegram
from utils import export_tasks_csv, split_message


class ProxyConfigTests(unittest.TestCase):
    """Проверки URL прокси и сообщений без раскрытия учётных данных."""

    def test_supported_proxy_urls(self) -> None:
        """Разрешать прямое подключение и поддерживаемые схемы с авторизацией."""
        self.assertIsNone(validate_proxy_url("  "))
        for url in [
            "http://127.0.0.1:8080", "socks4://localhost:1080",
            "socks5://user:p%40ss@localhost:1080", "socks5://[::1]:1080",
        ]:
            self.assertEqual(validate_proxy_url(url), url)

    def test_invalid_proxy_urls(self) -> None:
        """Отклонять неподдерживаемые схемы и неверные порты без вывода пароля."""
        for url in [
            "localhost:1080", "https://localhost:8080", "http://localhost",
            "socks5://localhost:0", "http://localhost:99999",
            "http://user:secret@localhost:bad", "http://localhost:8080/path",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError) as error:
                validate_proxy_url(url)
            self.assertNotIn("secret", str(error.exception))


class ProjectTests(unittest.IsolatedAsyncioTestCase):
    """Изолировать БД и диспетчер для каждого сценария."""

    async def asyncSetUp(self) -> None:
        """Создать временную базу и диспетчер с подменённой отправкой API."""
        self.directory = tempfile.TemporaryDirectory()
        db.configure_database(Path(self.directory.name) / "test.db")
        await db.init_db()
        importlib.reload(admin)
        importlib.reload(common)
        self.dispatcher = Dispatcher()
        self.dispatcher.message.outer_middleware(DatabaseErrorMiddleware())
        self.dispatcher.callback_query.outer_middleware(DatabaseErrorMiddleware())
        admin.router.message.middleware(AdminMiddleware(1))
        admin.router.callback_query.middleware(AdminMiddleware(1))
        self.dispatcher.include_routers(admin.router, common.router)
        self.bot = Bot("123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
        self.bot.session = AsyncMock()
        self.bot.session.return_value = True
        self.sequence = 0

    async def asyncTearDown(self) -> None:
        """Закрыть хранилище FSM и удалить временные данные."""
        await self.dispatcher.storage.close()
        self.directory.cleanup()

    async def message(self, text: str, user_id: int = 2) -> None:
        """Передать диспетчеру личное текстовое сообщение от заданного пользователя."""
        self.sequence += 1
        event = Message(
            message_id=self.sequence, date=datetime.now(timezone.utc),
            chat=Chat(id=user_id, type="private"),
            from_user=User(id=user_id, is_bot=False, first_name="Сергей"), text=text,
        )
        await self.dispatcher.feed_update(
            self.bot, Update(update_id=self.sequence, message=event), admin_id=1
        )

    async def callback(self, data: str, user_id: int = 1) -> None:
        """Передать callback в диспетчер, включая проверку административного middleware."""
        self.sequence += 1
        event = CallbackQuery(
            id=str(self.sequence), chat_instance="test", data=data,
            from_user=User(id=user_id, is_bot=False, first_name="Автор"),
        )
        await self.dispatcher.feed_update(
            self.bot, Update(update_id=self.sequence, callback_query=event), admin_id=1
        )

    async def test_database_lifecycle(self) -> None:
        """Проверить сохранение, имена, фильтр автора, обновления и удаление."""
        first = await db.add_task("Первая", 10, "Анна")
        await db.add_task("Вторая", 20)
        await db.init_db()
        tasks = await db.get_user_tasks(10)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["user_name"], "Анна")
        self.assertEqual(tasks[0]["status"], "Активна")
        self.assertEqual(tasks[0]["group"], "Общие")
        self.assertTrue(await db.update_task_status(first, "Готово"))
        self.assertTrue(await db.update_task_type(first, "Рабочие"))
        self.assertEqual((await db.get_user_tasks(10))[0]["status"], "Готово")
        self.assertTrue(await db.delete_task(first))
        self.assertFalse(await db.delete_task(first))
        self.assertFalse(await db.update_task_type(first, "Нет"))

    async def test_add_fsm_and_cancel(self) -> None:
        """Не сохранять команды вместо заметок, изолировать участников, отменять ввод."""
        await self.message("/start")
        await self.message("/add")
        await self.message("/list")
        await self.message("Чужой текст", user_id=3)
        self.assertEqual(await db.get_all_tasks(), [])
        await self.message("  Текст с эмодзи 📝  ")
        tasks = await db.get_all_tasks()
        self.assertEqual(tasks[0]["text"], "Текст с эмодзи 📝")
        self.assertEqual(tasks[0]["user"], 2)
        await self.message("/add")
        await self.message("/cancel")
        await self.message("Не сохранять")
        self.assertEqual(len(await db.get_all_tasks()), 1)

    async def test_admin_permissions_and_confirmation(self) -> None:
        """Запретить управление обычному участнику и удалять только по подтверждению."""
        task_id = await db.add_task("Задача", 2)
        await self.message(f"/delete {task_id}")
        await self.message(f"/change_status {task_id} Взломано")
        await self.callback(f"delete:yes:{task_id}:1", user_id=2)
        self.assertEqual((await db.get_all_tasks())[0]["status"], "Активна")
        await self.message(f"/delete {task_id}", user_id=1)
        self.assertEqual(len(await db.get_all_tasks()), 1)
        await self.callback(f"delete:no:{task_id}:1")
        self.assertEqual(len(await db.get_all_tasks()), 1)
        await self.message(f"/change_status {task_id} В работе", user_id=1)
        await self.message(f"/change_type {task_id} Рабочие задачи", user_id=1)
        task = (await db.get_all_tasks())[0]
        self.assertEqual(task["status"], "В работе")
        self.assertEqual(task["group"], "Рабочие задачи")
        await self.callback(f"delete:yes:{task_id}:1")
        self.assertEqual(await db.get_all_tasks(), [])

    async def test_invalid_input_and_database_error(self) -> None:
        """Проверить неверные аргументы и понятный ответ при недоступной SQLite."""
        await db.add_task("Сохранить", 2)
        for command in ["/delete -1", "/delete 1 extra", "/change_status 1", "/change_type 0 x"]:
            await self.message(command, user_id=1)
        self.assertEqual(len(await db.get_all_tasks()), 1)
        db.configure_database(Path(self.directory.name) / "missing" / "bad.db")
        with self.assertLogs("middlewares", level="ERROR"):
            await self.message("/list")
        sent = self.bot.session.call_args.args[1]
        self.assertIn("базе данных", sent.text)

    async def test_csv_and_list(self) -> None:
        """Сохранить запятые, кавычки и многострочный текст в CSV, выгрузить через команду."""
        text = 'Текст, "кавычки"\nНовая строка'
        await db.add_task(text, 2, "Сергей")
        rows = list(csv.DictReader(io.StringIO(
            export_tasks_csv(await db.get_all_tasks()).decode("utf-8-sig")
        )))
        self.assertEqual(rows[0]["text"], text)
        self.assertEqual(rows[0]["user"], "Сергей")
        await self.message("/list")
        await self.message("/list_csv")
        document = self.bot.session.call_args.args[1].document
        self.assertEqual(document.filename, "notes.csv")
        self.assertTrue(document.data.startswith(b"\xef\xbb\xbf"))

    def test_telegram_unicode_limit(self) -> None:
        """Проверить разбиение длинного текста, включая двухкодовые эмодзи."""
        text = "📝" * 3000 + "Конец"
        parts = split_message(text)
        self.assertEqual("".join(parts), text)
        self.assertTrue(all(len(part.encode("utf-16-le")) // 2 <= 4000 for part in parts))

    async def test_startup_recovers_from_timeout(self) -> None:
        """Повторить настройку меню после сетевого тайм-аута без остановки бота."""
        bot = AsyncMock()
        bot.set_my_commands.side_effect = [
            TelegramNetworkError(method=SetMyCommands(commands=[]), message="timeout"), True,
        ]
        with patch("main.asyncio.sleep", new_callable=AsyncMock) as sleep:
            with self.assertLogs("main", level="WARNING"):
                await prepare_telegram(bot, [])
        self.assertEqual(bot.set_my_commands.await_count, 2)
        sleep.assert_awaited_once_with(2)

    async def test_proxy_session_disables_connection_reuse(self) -> None:
        """Проверить реальные параметры коннектора, не подключаясь к сети."""
        session = create_session("socks5://127.0.0.1:10808")
        try:
            client = await session.create_session()
            self.assertTrue(client.connector.force_close)
        finally:
            await session.close()

    async def test_network_error_does_not_replay_update(self) -> None:
        """Сетевую ошибку ответа обрабатывать отдельно от изменения заметок."""
        from aiogram.filters import ExceptionTypeFilter

        self.dispatcher.errors.register(handle_network_error, ExceptionTypeFilter(TelegramNetworkError))
        self.bot.session.side_effect = TelegramNetworkError(
            method=SetMyCommands(commands=[]), message="connection lost"
        )
        with self.assertLogs("main", level="WARNING"):
            await self.message("/start")
        self.assertEqual(self.bot.session.call_count, 1)


if __name__ == "__main__":
    unittest.main()
