"""Форматирование заметок и экспорт CSV в памяти, без временных файлов."""

import csv
import io
from typing import Iterable, List

from database import Task

MAX_NOTE_LENGTH = 3000


def format_task(task: Task) -> str:
    """Сформировать текст заметки; пример: format_task((await get_all_tasks())[0])."""
    author = task.get("user_name") or str(task["user"])
    return (
        f"📝 Заметка #{task['id']}\n"
        f"Пользователь: {author} (ID: {task['user']})\n"
        f"Текст: {task['text']}\n"
        f"Статус: {task['status']}\n"
        f"Тип: {task['group']}\n"
        f"Создана (UTC): {task['created_at']}"
    )


def split_message(text: str, limit: int = 4000) -> List[str]:
    """Разделить текст по лимиту Telegram с учётом UTF-16, включая эмодзи."""
    parts = []
    current = []
    size = 0
    for character in text:
        width = len(character.encode("utf-16-le")) // 2
        if size + width > limit:
            parts.append("".join(current))
            current, size = [], 0
        current.append(character)
        size += width
    if current:
        parts.append("".join(current))
    return parts


def export_tasks_csv(tasks: Iterable[Task]) -> bytes:
    """Вернуть CSV с BOM для Excel; пример: export_tasks_csv(await get_all_tasks())."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["id", "text", "user", "status", "group", "created_at"])
    for task in tasks:
        writer.writerow([
            task["id"], task["text"], task.get("user_name") or task["user"],
            task["status"], task["group"], task["created_at"],
        ])
    return stream.getvalue().encode("utf-8-sig")
