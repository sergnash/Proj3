# 01. Первый бот и работа с API

Источник: https://vkbottle.readthedocs.io/ru/latest/tutorial/first-bot/ и https://vkbottle.readthedocs.io/ru/latest/low-level/api/

## API — запросы к ВК

`API` — готовый инструмент для запросов к API ВКонтакте с полной типизацией (пакет `vkbottle/types`).

```python
from vkbottle import API
```

Инициализация — строка (токен) или лист строк (токенов, конвертируется в token-generator).

```python
import asyncio
from vkbottle import API

async def main():
    api = API("token")
    await api.wall.post(message="#vkbottle прекрасен!")

asyncio.run(main())
```

## Важно про API

- Все методы пишутся в **snake_case**: `messages.getById` → `api.messages.get_by_id`.
- Параметры запроса передаются как аргументы метода.
- Вызовы — через `await` (только асинхронно).

Параметры конструктора `API`:

- **token** — токен сообщества/пользователя или генератор токенов
- **ignore_error** — игнорировать ошибки VK API
- **http_client** — клиент для запросов
- **request_rescheduler** — рещедулер запросов

## Captcha-хендлер

```python
from vkbottle import CaptchaError

bot = ...

async def captcha_handler(e: CaptchaError):
    ...
    return code

bot.api.add_captcha_handler(captcha_handler)
```

## Первый бот

Импорт `Bot` — только для **групп** (юзербот: см. `high-level/user/`).

```python
from vkbottle.bot import Bot
```

Инициализация — `token` **или** `api`:

```python
# Инициализация токеном
bot = Bot(token="token")
# (или) Инициализация с апи
bot = Bot(api=api)
```

Полный первый бот:

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")

@bot.on.message(text="Привет")
async def hi_handler(message: Message):
    users_info = await bot.api.users.get(message.from_id)
    await message.answer("Привет, {}".format(users_info[0].first_name))

bot.run_forever()
```

### Разбор

- `@bot.on.message(text="Привет")` — декоратор: если сообщение проходит правило, срабатывает хендлер.
- `bot.labeler` / `bot.on` — labeler, добавляющий хендлеры (`.on` — legacy-алиас).
- `message.answer(...)` — шорткат для `messages.send`, **не требует** `peer_id` и `random_id`.
- `bot.run_forever()` — синхронный запуск longpoll; в асинхронной среде — `await run_polling()`.
- Если не работает — проверьте галочки Long Poll в настройках группы (нужные события, стабильная версия API **5.131**).

### Декораторы сообщений

| Декоратор | Что обрабатывает |
|-----------|------------------|
| `.message` | и беседы, и личные переписки |
| `.private_message` | только личные переписки |
| `.chat_message` | только беседы |

## Запрос метода, которого нет во фреймворке

Возвращает **словарь** с JSON, а не типизированный объект:

```python
import asyncio
from vkbottle.api import API

api = API("token")

async def main():
    await api.request("users.get", {})  # Single request
    # Multiple request for one session
    async for response in api.request_many(
        [api.APIRequest("users.get", {}), api.APIRequest("groups.get", {})]
    ):
        print(response)

asyncio.run(main())
```

Для бота (класс API уже внутри, инициализировать не надо):

```python
import asyncio
from vkbottle.bot import Bot

bot = Bot("token")

async def main():
    print(await bot.api.request("users.get", {}))  # Single request
    # Multiple request for one session
    async for response in bot.api.request_many(
        [bot.api.APIRequest("users.get", {}), bot.api.APIRequest("groups.get", {})]
    ):
        print(response)

asyncio.run(main())
```

Через объект `Message` — `Message.ctx_api`:

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")
admin_ids = [1, 100]

@bot.on.message(text="админы")
async def who_admins(message: Message):
    admins = [f"{adm.first_name} {adm.last_name}" for adm in (await message.ctx_api.users.get(admin_ids))]
    print((await message.ctx_api.request("users.get", {"user_ids": admin_ids})))
    await message.answer(f"Администраторы этого бота: {' '.join(admins)}")

bot.run_forever()
```

## Токены

- **Токен пользователя**: проще всего https://vkhost.github.io
- **Токен сообщества**: [Быстрый старт бота](https://dev.vk.ru/api/bots/getting-started) — у бота не все методы доступны (см. картинку на странице туториала).
