# 05. Мидлвари и Return-менеджеры

Источники:
- https://vkbottle.readthedocs.io/ru/latest/high-level/handling/middleware/
- https://vkbottle.readthedocs.io/ru/latest/high-level/handling/return-manager/
- https://vkbottle.readthedocs.io/ru/latest/tutorial/middlewares-return-managers/

## Мидлвари

Внешние слои, покрывающие обработку хендлеров. Два состояния:
- **pre** — до поиска хендлера (когда уже найден нужный view)
- **post** — после обработки хендлера (известно, какие хендлеры сработали и что вернули)

Абстрактный класс — `BaseMiddleware`; тип ивента указывается в дженерике.
`pre`/`post` не принимают аргументов, возвращают `None`.

Возможности внутри:
- `self.stop(ошибка)` — срочно остановить исполнение view
- `self.send({ключ: значение})` — добавить аргументы в контекст (ключ = имя аргумента)

Атрибуты `BaseMiddleware`:
- `event` — сам ивент
- `view: ABCView` — view, обработавший ивент
- `handle_responses: list` — всё, что вернули хендлеры, по порядку
- `handlers: list[ABCHandler]` — все исполненные хендлеры

Тип ивента: для `message_view` — `Message`, для `raw_event_view` — словарь.

```python
from vkbottle import BaseMiddleware
from vkbottle.bot import Message

class MyMiddleware(BaseMiddleware[Message]):
    ...
```

### Пример: фильтрация ботов (pre)

```python
from vkbottle.bot import Message
from vkbottle import BaseMiddleware, MiddlewareResponse

class NoBotMiddleware(BaseMiddleware[Message]):
    async def pre(self):
        if self.event.from_id < 0:
            self.stop("from_id меньше 0")
```

### Пример: логирование (post)

```python
from vkbottle.bot import Message
from vkbottle import BaseMiddleware

class LogMiddleware(BaseMiddleware[Message]):
    async def post(self):
        if not self.handlers:
            return
        print(f"{len(self.handlers)} хендлеров сработало на сообщение. "
              f"Они вернули {self.handle_responses}, "
              f"все они принадлежали к view {self.view}")
```

`pre` и `post` можно использовать одновременно в одном мидлваре.

### Регистрация

View `MessageView` в лейблере — по адресу `.message_view`; у каждого view есть `register_middleware`:

```python
bot.labeler.message_view.register_middleware(NoBotMiddleware)
bot.labeler.message_view.register_middleware(LogMiddleware)
```

`register_middleware` можно использовать и как декоратор.

## Return-менеджеры

Обрабатывают то, что **возвращается** из хендлеров. Для каждого view можно установить `handler_return_manager`; по умолчанию предустановлены в некоторых view.

Для сообщений (MessageView):

| Тип значения | Что произойдёт |
|--------------|----------------|
| `str` | строка отправится как сообщение |
| `tuple` / `list` | каждый элемент конвертируется в строку и отправляется как сообщение |
| `dict` | словарь распакуется как kwargs для `message.answer` |

Реализация менеджера из коробки:

```python
from vkbottle import BaseReturnManager
from vkbottle.bot import Message
from typing import Union

class BotMessageReturnHandler(BaseReturnManager):
    @BaseReturnManager.instance_of(str)
    async def str_handler(self, value: str, message: Message, _: dict[str, Any]):
        await message.answer(value)

    @BaseReturnManager.instance_of((tuple, list))
    async def iter_handler(self, value: tuple | list, message: Message, _: dict[str, Any]):
        [await message.answer(str(e)) for e in value]

    @BaseReturnManager.instance_of(dict)
    async def dict_handler(self, value: dict, message: Message, _: dict[str, Any]):
        await message.answer(**value)
```

Аргументы хендлера менеджера:
1. значение, возвращённое из хендлера
2. объект ивента
3. данные из рулзов и мидлварей

Декоратор `instance_of` принимает тип или кортеж типов.
