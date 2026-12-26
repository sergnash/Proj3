"""Удаление с подтверждением и изменение полей заметок администратором."""

from typing import Optional, Tuple

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from database import delete_task, update_task_status, update_task_type
from keyboards import delete_keyboard

router = Router(name="admin")


def parse_arguments(args: Optional[str], with_value: bool = False) -> Tuple[int, str]:
    """Проверить ID и необязательное значение; пример: parse_arguments('1 Готово', True)."""
    parts = (args or "").split(maxsplit=1)
    if not parts or not parts[0].isascii() or not parts[0].isdigit():
        raise ValueError("ID должен быть положительным целым числом.")
    task_id = int(parts[0])
    if not 0 < task_id <= 9223372036854775807:
        raise ValueError("ID должен быть положительным числом в диапазоне SQLite INTEGER.")
    value = parts[1].strip() if len(parts) == 2 else ""
    if with_value and (not value or len(value) > 100 or any(ord(c) < 32 for c in value)):
        raise ValueError("Статус или тип должен содержать от 1 до 100 символов без переносов строк.")
    if not with_value and len(parts) > 1:
        raise ValueError("После команды укажите только ID заметки.")
    return task_id, value


@router.message(Command("delete"))
async def request_delete(message: Message, command: CommandObject, admin_id: int) -> None:
    """Запросить подтверждение удаления; пример: /delete 1."""
    try:
        task_id, _ = parse_arguments(command.args)
    except ValueError as error:
        await message.answer(f"{error}\nИспользование: /delete <id>")
        return
    await message.answer(
        f"Удалить заметку #{task_id}?", reply_markup=delete_keyboard(task_id, admin_id)
    )


@router.callback_query(F.data.startswith("delete:"))
async def confirm_delete(callback: CallbackQuery) -> None:
    """Удалить только после подтверждения инициатором с проверенными правами."""
    parts = (callback.data or "").split(":")
    if len(parts) != 4 or parts[1] not in {"yes", "no"}:
        await callback.answer("Некорректное подтверждение.", show_alert=True)
        return
    try:
        task_id, _ = parse_arguments(parts[2])
        owner_id = int(parts[3])
    except ValueError:
        await callback.answer("Некорректное подтверждение.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это подтверждение другого пользователя.", show_alert=True)
        return
    if parts[1] == "no":
        text = "Удаление отменено."
    else:
        deleted = await delete_task(task_id)
        text = f"✅ Заметка #{task_id} удалена." if deleted else f"Заметка #{task_id} не найдена."
    await callback.answer(text)
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=None)


@router.message(Command("change_status", "change_type"))
async def change_field(message: Message, command: CommandObject) -> None:
    """Обновить произвольный непустой статус/тип; пример: /change_status 1 Готово."""
    try:
        task_id, value = parse_arguments(command.args, with_value=True)
    except ValueError as error:
        await message.answer(f"{error}\nИспользование: /{command.command} <id> <значение>")
        return
    is_status = command.command == "change_status"
    update = update_task_status if is_status else update_task_type
    changed = await update(task_id, value)
    if not changed:
        await message.answer(f"Заметка #{task_id} не найдена.")
        return
    label = "Статус" if is_status else "Тип"
    await message.answer(f"✅ {label} заметки #{task_id} изменён на: {value}")
