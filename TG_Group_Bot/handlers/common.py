"""Общие команды, пошаговое добавление заметки и экспорт команды в CSV."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, ForceReply, Message

from database import add_task, get_all_tasks
from keyboards import main_keyboard
from utils import MAX_NOTE_LENGTH, export_tasks_csv, format_task, split_message

router = Router(name="common")


class AddNote(StatesGroup):
    """Состояния диалога добавления заметки."""

    waiting_for_text = State()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext, admin_id: int) -> None:
    """Показать инструкции и сбросить незавершённый ввод."""
    await state.clear()
    text = (
        "Привет! Я помогу вести общие заметки команды.\n\n"
        "/add — добавить заметку\n/list — все заметки команды\n"
        "/list_csv — выгрузить все заметки в CSV\n/cancel — отменить ввод\n\n"
        "Все пользователи бота могут видеть заметки и экспортировать их."
    )
    if message.from_user and message.from_user.id == admin_id:
        text += (
            "\n\nКоманды администратора:\n/delete <id> — удалить с подтверждением\n"
            "/change_status <id> <статус> — изменить статус\n"
            "/change_type <id> <тип> — изменить тип"
        )
    await message.answer(text, reply_markup=main_keyboard())


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext) -> None:
    """Отменить ввод заметки в любом состоянии."""
    await state.clear()
    await message.answer("Ввод отменён.", reply_markup=main_keyboard())


@router.message(Command("add"))
async def request_note(message: Message, state: FSMContext) -> None:
    """Начать FSM-диалог; пример команды: /add."""
    await state.set_state(AddNote.waiting_for_text)
    # Ответ на сообщение бота доставляется и при включённом Group Privacy.
    await message.reply(
        f"Введите текст заметки (до {MAX_NOTE_LENGTH} символов). Отмена: /cancel",
        reply_markup=ForceReply(selective=True, input_field_placeholder="Текст заметки"),
    )


@router.message(Command("list"))
async def list_notes(message: Message) -> None:
    """Вывести все заметки частями, не превышающими лимит Telegram."""
    tasks = await get_all_tasks()
    if not tasks:
        await message.answer("Заметок пока нет. Добавьте первую: /add")
        return
    text = "📋 Заметки команды:\n\n" + "\n\n".join(format_task(task) for task in tasks)
    for part in split_message(text):
        await message.answer(part)


@router.message(Command("list_csv"))
async def list_csv(message: Message) -> None:
    """Отправить CSV всех заметок, включая заголовок при пустой базе."""
    tasks = await get_all_tasks()
    document = BufferedInputFile(export_tasks_csv(tasks), filename="notes.csv")
    await message.answer_document(document, caption=f"Заметки команды: {len(tasks)}")


@router.message(AddNote.waiting_for_text, F.text, ~F.text.startswith("/"))
async def save_note(message: Message, state: FSMContext) -> None:
    """Проверить текст, сохранить заметку от имени автора и завершить FSM."""
    text = (message.text or "").strip()
    if not text or len(text) > MAX_NOTE_LENGTH:
        await message.answer(f"Введите от 1 до {MAX_NOTE_LENGTH} символов или /cancel.")
        return
    if not message.from_user:
        await message.answer("Не удалось определить автора. Отправьте сообщение от своего аккаунта.")
        return
    task_id = await add_task(text, message.from_user.id, message.from_user.full_name)
    await state.clear()
    await message.answer(f"✅ Заметка добавлена! ID: {task_id}", reply_markup=main_keyboard())


@router.message(AddNote.waiting_for_text)
async def invalid_note(message: Message) -> None:
    """Объяснить, что в диалоге ожидается текст, а не вложение или команда."""
    await message.answer("Ожидаю текст заметки. Для отмены используйте /cancel.")
