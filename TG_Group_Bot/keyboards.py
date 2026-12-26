"""Reply-клавиатура основных команд и inline-подтверждение удаления."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup


def main_keyboard() -> ReplyKeyboardMarkup:
    """Вернуть клавиатуру доступных всем команд."""
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="/add"), KeyboardButton(text="/list")],
        [KeyboardButton(text="/list_csv"), KeyboardButton(text="/cancel")],
    ], resize_keyboard=True)


def delete_keyboard(task_id: int, admin_id: int) -> InlineKeyboardMarkup:
    """Привязать подтверждение к заметке и инициатору удаления."""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Удалить", callback_data=f"delete:yes:{task_id}:{admin_id}"),
        InlineKeyboardButton(text="Отмена", callback_data=f"delete:no:{task_id}:{admin_id}"),
    ]])
