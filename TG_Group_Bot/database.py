"""Асинхронные CRUD-функции SQLite; блокирующие запросы выполняются в потоке."""

import asyncio
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, TypeVar

Task = Dict[str, Any]
T = TypeVar("T")
_database_path = Path(__file__).resolve().parent / "notes.db"


class DatabaseError(Exception):
    """Ошибка хранения данных с безопасным для пользователя описанием."""


def configure_database(path: Path) -> None:
    """Задать путь перед запуском бота; пример: configure_database(Path('notes.db'))."""
    global _database_path
    _database_path = Path(path)


async def _run(operation: Callable[[sqlite3.Connection], T]) -> T:
    """Выполнить операцию с отдельным соединением и транзакцией в рабочем потоке."""
    def execute() -> T:
        try:
            with closing(sqlite3.connect(str(_database_path), timeout=10)) as connection:
                connection.row_factory = sqlite3.Row
                with connection:
                    return operation(connection)
        except sqlite3.Error as error:
            raise DatabaseError("Не удалось выполнить операцию с базой данных.") from error

    return await asyncio.to_thread(execute)


async def init_db() -> None:
    """Создать таблицы, если они отсутствуют; пример: await init_db()."""
    def create(connection: sqlite3.Connection) -> None:
        # group — ключевое слово SQL, поэтому имя столбца всегда экранируется.
        connection.execute('''CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            user INTEGER NOT NULL,
            status TEXT DEFAULT 'Активна',
            "group" TEXT DEFAULT 'Общие',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        connection.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL
        )''')
    await _run(create)


async def add_task(text: str, user_id: int, user_name: str = "") -> int:
    """Сохранить заметку и имя автора, вернуть ID; await add_task('Текст', 123)."""
    if not text.strip():
        raise ValueError("Текст заметки не должен быть пустым.")

    def insert(connection: sqlite3.Connection) -> int:
        if user_name:
            connection.execute(
                "INSERT INTO users (id, name) VALUES (?, ?) "
                "ON CONFLICT(id) DO UPDATE SET name = excluded.name",
                (user_id, user_name),
            )
        cursor = connection.execute(
            "INSERT INTO tasks (text, user) VALUES (?, ?)", (text.strip(), user_id)
        )
        return int(cursor.lastrowid)
    return await _run(insert)


async def _get_tasks(user_id: Optional[int] = None) -> List[Task]:
    """Прочитать заметки с именами авторов и необязательным фильтром по ID."""
    def select(connection: sqlite3.Connection) -> List[Task]:
        query = "SELECT tasks.*, users.name AS user_name FROM tasks LEFT JOIN users ON users.id = tasks.user"
        params = ()
        if user_id is not None:
            query += " WHERE tasks.user = ?"
            params = (user_id,)
        query += " ORDER BY tasks.id"
        return [dict(row) for row in connection.execute(query, params).fetchall()]
    return await _run(select)


async def get_user_tasks(user_id: int) -> List[Task]:
    """Вернуть заметки одного автора; пример: await get_user_tasks(123)."""
    return await _get_tasks(user_id)


async def get_all_tasks() -> List[Task]:
    """Вернуть все заметки команды по возрастанию ID."""
    return await _get_tasks()


async def delete_task(task_id: int) -> bool:
    """Удалить заметку по ID, вернуть False, если она уже отсутствует."""
    return await _run(lambda connection: connection.execute(
        "DELETE FROM tasks WHERE id = ?", (task_id,)
    ).rowcount > 0)


async def _update_task(task_id: int, column: str, value: str) -> bool:
    """Изменить только разрешённое поле; значения передаются через SQL-параметры."""
    if column not in {"status", "group"}:
        raise ValueError("Недопустимое поле заметки.")
    if not value.strip() or len(value.strip()) > 100:
        raise ValueError("Значение должно содержать от 1 до 100 символов.")
    return await _run(lambda connection: connection.execute(
        f'UPDATE tasks SET "{column}" = ? WHERE id = ?', (value.strip(), task_id)
    ).rowcount > 0)


async def update_task_status(task_id: int, status: str) -> bool:
    """Изменить статус, вернуть признак наличия заметки."""
    return await _update_task(task_id, "status", status)


async def update_task_type(task_id: int, task_type: str) -> bool:
    """Изменить тип заметки (столбец group), вернуть признак её наличия."""
    return await _update_task(task_id, "group", task_type)
