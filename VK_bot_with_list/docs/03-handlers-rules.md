# 03. Хендлеры, правила (rules), Labeler

Источники:
- https://vkbottle.readthedocs.io/ru/latest/high-level/handling/handler/
- https://vkbottle.readthedocs.io/ru/latest/high-level/handling/rules/
- https://vkbottle.readthedocs.io/ru/latest/tutorial/rules/
- https://vkbottle.readthedocs.io/ru/latest/high-level/bot/labeler/

## Хендлеры

Хендлеры — конечная точка в обработке событий.

- **Блокирующие** (по умолчанию): нашёлся подходящий хендлер — другие не проверяются.
- **Неблокирующие**: количество выполняемых хендлеров не ограничено.

Хендлеры лейблируются декораторами через `Labeler`:

```python
from vkbottle.bot import Bot, Message

bot = Bot("token")

@bot.on.message()
async def any_message(message: Message):
    await message.answer("Привет я бот")

bot.run_forever()
```

### Типы хендлеров сообщений

| Декоратор | Правило |
|-----------|---------|
| `message` | без предустановленного PeerRule |
| `chat_message` | `PeerRule(True)` |
| `private_message` | `PeerRule(False)` |

Декоратор принимает инстансы правил (`ABCRule`) позиционно и значения custom_rules — через `kwargs`.

Если правило вернуло словарь, он распакуется и передан в хендлер, если тот принимает эти аргументы:

```python
# Кастомное правило MyRule возвращает словарь `{"some_key": "some_value"}`
@bot.on.message(MyRule())
async def some_key_handler(message: Message, some_key: str):
    await message.answer(f"some_key={some_value}")

@bot.on.message(MyRule())
async def regular_handler(message: Message):
    await message.answer("Этот хендлер не принимает аргумент 'some_key', поэтому он и не был передан")

@bot.on.message(MyRule())
async def kwargs_handler(message: Message, **kwargs: Any):
    await message.answer(f"В хендлере переданы аргументы: {kwargs}")
    # В хендлере переданы аргументы: {"some_key": "some_value"}
```

## Встроенные правила — шорткаты (Labeler Custom Rules)

Из `high-level/handling/rules/`:

| Шорткат | Класс |
|---------|-------|
| `from_chat` | `PeerRule` |
| `mention` | `MentionRule` |
| `command` | `CommandRule` |
| `from_user` | `FromUserRule` |
| `peer_ids` | `FromPeerRule` |
| `sticker` | `StickerRule` |
| `attachment` | `AttachmentTypeRule` |
| `levenshtein` / `lev` | `LevenshteinRule` |
| `length` | `MessageLengthRule` |
| `action` | `ChatActionRule` |
| `payload` | `PayloadRule` |
| `payload_contains` | `PayloadContainsRule` |
| `payload_map` | `PayloadMapRule` |
| `func` | `FuncRule` |
| `coroutine` / `coro` | `CoroutineRule` |
| `state` | `StateRule` |
| `state_group` | `StateGroupRule` |
| `regexp` / `regex` | `RegexRule` |
| `macro` | `MacroRule` |
| `text` | `VBMLRule` |
| `fuzzy` | `FuzzyTextRule` |

Внимание: все встроенные рулзы работают только с объектами `Message` и `MessageEvent` из `vkbottle.bot`; для сырых евентов — своя реализация.
Логика рулзов: https://github.com/vkbottle/vkbottle/blob/master/vkbottle/dispatch/rules/base.py

## Использование правил (туториал)

1. Импорт напрямую:

```python
from vkbottle.dispatch.rules.base import CommandRule

@bot.on.message(CommandRule("say", ["!", "/"], 1))
async def say_handler(message: Message, args: tuple[str]):
    await message.answer(f"<<{args[0]}>>")
```

2. Шорткат:

```python
@bot.on.message(command=("say", 1))
async def say_handler(message: Message, args: tuple[str]):
    await message.answer(f"<<{args[0]}>>")
```

Некоторые правила принимают итерируемый объект: `@bot.on.message(command=("help", 0))`.

## Свои правила

Правило — класс по интерфейсу `ABCRule` с одним async-методом `check`: возвращает `False`, `True` или словарь с аргументами для распаковки в хендлер.

```python
from typing import Union
from vkbottle.bot import Message
from vkbottle.dispatch.rules import ABCRule

class MyRule(ABCRule[Message]):
    async def check(self, event: Message) -> dict[str, Any] | bool:
        ...
```

Пример — длина сообщения < 100:

```python
from typing import Union
from vkbottle.bot import Message
from vkbottle.dispatch.rules import ABCRule

class MyRule(ABCRule[Message]):
    async def check(self, event: Message) -> bool:
        return len(event.text) < 100
```

Использование: `@bot.on.message(MyRule())`.

С параметром и регистрацией в custom_rules:

```python
# Новый вид правила
class MyRule(ABCRule[Message]):
    def __init__(self, lt: int = 100):
        self.lt = lt
    async def check(self, event: Message) -> bool:
        return len(event.text) < self.lt
```

Регистрация (до объявления хендлеров):

```python
bot.labeler.custom_rules["my_rule"] = MyRule
```

Использование шорткатом:

```python
@bot.on.message(my_rule=50)
```

### Правила-врапперы

`func` (для `FuncRule`), `coro`/`coroutine` (для `CoroutineRule`):

```python
@bot.on.message(func=lambda message: len(message.text) < 100)
```

## Labeler (Bot-Labeler)

Удобная оболочка над роутерами; создаёт хендлеры; может быть портабельным диспатчером.
Метод `load` загружает хендлеры и мидлвари из переданного лейблера — для разбивания кода.

### bot.py

```python
from vkbottle import Bot
from routes import labelers

bot = Bot("token")

for custom_labeler in labelers:
    bot.labeler.load(custom_labeler)

bot.run_forever()
```

### routes/__init__.py

```python
from . import greetings, goodbyes

labelers = [greetings.bl, goodbyes.bl]
```

### routes/greetings.py

```python
from vkbottle.bot import BotLabeler, Message

bl = BotLabeler()

@bl.message(text=["привет", "хай", "здравствуй"])
async def greeting(message: Message):
    await message.answer("Привет, друг")
```

### routes/goodbyes.py

```python
from vkbottle.bot import BotLabeler, Message

bl = BotLabeler()

@bl.message(text=["пока", "до свидания"])
async def greeting(message: Message):
    await message.answer("До новых встреч")
```

## Роутер (Router)

Принимает запрос и передаёт в подходящий view; переватывает ошибки view.

Атрибуты:
- `views` — словарь с view
- `state_dispenser` — хранение состояний
- `error_handler` — обработка ошибок

Методы:
- `route` — принимает событие и контекст API, передаёт в подходящий view
- `construct` — принимает атрибуты роутера и устанавливает их
- `add_view` — добавляет view в словарь views
- `view` — декоратор, добавляющий view в словарь views

## Устаревшее: Blueprint

Blueprint устарел и будет удалён; для разделения кода см. [07-code-separation.md](07-code-separation.md).
