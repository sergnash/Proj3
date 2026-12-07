# 08. Обработка ошибок

Источник: https://vkbottle.readthedocs.io/ru/latest/tutorial/error-handling/

## VKAPIError

Подтип `CodeException`: ошибка идентифицируется в `except` и без кода (`except VKAPIError`), и с кодом (`except VKAPIError[code]`).

Поля:
- `code` — код ошибки, int
- `error_msg` — описание ошибки, str

```python
from vkbottle import VKAPIError

try:
    await api.wall.post()
except VKAPIError as e:
    print("Возникла ошибка", e.code)
```

## Конкретный код ошибки

Список ошибок ВК: https://dev.vk.ru/reference/errors

```python
try:
    await api.messages.send(peer_id=1, message="привет!", random_id=0)
except VKAPIError[902] as e:
    print("не могу отправить сообщение из-за настроек приватности")
except VKAPIError as e:
    print("не могу отправить:", e.error_msg)
```

## Специфичные ошибки

Например, `CaptchaError`:
- `captcha_sid` — идентификатор captcha, str
- `captcha_img` — ссылка на изображение, str

## ErrorHandler

Техническая документация: https://vkbottle.readthedocs.io/ru/latest/low-level/exception_handling/error-handler/

4 метода:
- `register_error_handler` — декоратор: типы ошибок + async-хендлер; сработает при одной из указанных ошибок (или подтипа)
- `register_undefined_error_handler` — для неизвестных ошибок
- `handle` — передаёт ошибку в зарегистрированный хендлер; если нет — поднимает её
- `catch` — декоратор: ловит ошибки из декорированной функции и передаёт в `handle`

```python
from vkbottle import Bot, VKAPIError

bot = Bot("token")

@bot.error_handler.register_error_handler(RuntimeError)
async def runtime_error_handler(e: RuntimeError):
    print("возникла ошибка runtime", e)

@bot.error_handler.register_error_handler(VKAPIError[902])
async def unable_to_write_handler(e: VKAPIError):
    print("человек не разрешил отправлять сообщения", e)
```

Несколько типов сразу:

```python
from typing import Union
from vkbottle import Bot, VKAPIError

bot = Bot("token")

@bot.error_handler.register_error_handler(TypeError, ValueError)
async def type_or_value_error_handler(e: TypeError | ValueError):
    print("возникла ошибка type или value", e)

@bot.error_handler.register_error_handler(*VKAPIError[6, 9])
async def limit_reached_write_handler(e: VKAPIError):
    print("ой, слишком много запросов", e)
```

Параметр `redirect_arguments: bool` у `ErrorHandler` позволяет передавать в хендлер аргументы из функции, задекорированной `catch`; в связке с ботом — контекстные аргументы из правил и мидлварей.
