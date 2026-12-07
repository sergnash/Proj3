# 09. Инструменты: Uploaders, Multibot, Callback API, User

Источники:
- https://vkbottle.readthedocs.io/ru/latest/tools/uploaders/
- https://vkbottle.readthedocs.io/ru/latest/high-level/bot/multibot/
- https://vkbottle.readthedocs.io/ru/latest/tutorial/callback-bot/
- https://vkbottle.readthedocs.io/ru/latest/high-level/user/

## Uploaders (загрузка медиа)

Типы: audio, doc, photo, speech (для распознавания речи), video.

```python
from vkbottle import PhotoMessageUploader
from vkbottle.bot import Bot

bot = Bot("token")
photo_uploader = PhotoMessageUploader(bot.api)

@bot.on.message(text="photo")
async def handler(message):
    photo = await photo_uploader.upload(
        file_source="photo.png",
        peer_id=m.peer_id,
    )
    await message.answer(attachment=photo)

bot.run_forever()
```

### Интерфейс

Принимает `API` при инициализации. Два метода:
- `.upload(...)` — возвращает готовую строку аттачмента
- `.raw_upload(...)` — словарь с ответом сервера

Не все аплоадеры имеют `upload`. Сервер — `.get_server(...)`.

Методы базового класса:
- `.upload_files(url, files)` — POST-загрузка
- `.get_bytes_io(data)` — сырые байты → вид для ВК
- `.generate_attachment_string(attachment_type, owner_id, item_id, access_key)` — строка-медиа для отправки
- `.read(file_source)` — читает файл (строка → файл, байты → как есть)

Обычно нужен только `.upload`.

### Виды аплоадеров

- Фото: `PhotoMessageUploader`, `PhotoToAlbumUploader`, `PhotoWallUploader`, `PhotoFaviconUploader`, `PhotoChatFaviconUploader`, `PhotoMarketUploader`
- Документы: `DocWallUploader`, `DocMessagesUploader`, `VoiceMessageUploader`, `GraffitiUploader`
- `AudioUploader`, `VideoUploader`

## Multibot

Запускает несколько лонгполов на переданных API, события со всех обрабатывает один основной бот (чат-менеджер с субменеджерами и т.п.).

```python
run_multibot(bot, apis, polling_type=BotPolling)
```

- Импорт из `vkbottle.bot`
- Добавляет `run_polling` в таски, запускает eventloop
- Основному боту токен не нужен
- `apis` — любой итерируемый объект (можно свой генератор)
- `polling_type` — для кастомного поллинга

Пример: https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/multibot.py

## Callback API

Обязательно: свой сервер с доменным именем (DDNS не работает), опыт настройки веб-серверов.
Перед подключением — официальная инструкция: https://dev.vk.ru/api/callback/getting-started

1. Параметры:

```python
import os

TOKEN = os.getenv("VK_TOKEN") # ключ сообщества
url = os.getenv("VK_URL") # url = "http://example.com/whateveryouwnant"
title = os.getenv("VK_TITLE") # title = "server"
secret_key = os.getenv("VK_SECRET_KEY") # опционально
```

2. `BotCallback`:

```python
from vkbottle.callback import BotCallback

callback = BotCallback(
    url = url,
    title = title)
```

3. Бот:

```python
from vkbottle import Bot

bot = Bot(token=TOKEN, callback=callback)
```

4. Любой сервер (`aiohttp`, `flask`, `fastapi`) обрабатывает события:

```python
# event - событие, полученное от vk
await bot.process_event(event)
```

После подключения бот обрабатывает входящие сообщения; остальные события — включить в настройках группы.

Функции Bot для Callback: `bot.setup_webhook()`, `bot.process_event(event)`.

## User (юзербот)

`User` реализован «для галочки». Использование запрещено правилами ВК (6.3.9, 6.7). Ответственность за аккаунты — на вас; помощь в проблемах с юзерботом не гарантируется.
Также `User Long Poll API` сильно отличается от `Bot Long Poll API` — из-за этого универсальные типы не поддерживают всю специфику, нужны дженерики в `Rule` и `Middleware`.

Импорт из `vkbottle.user`:
- `User`
- `Blueprint`
- `UserLabeler`
- `Message`
- `run_multibot`
- `views`

Остальное идентично обычным ботам.

## Прочие tools (уровень tools)

Согласно https://vkbottle.readthedocs.io/ru/latest/tools/:
- Auth Flows — `tools/auth/`
- Formatting — `tools/formatting/` (см. [06-keyboards-attachments.md](06-keyboards-attachments.md))
- Keyboard — `tools/keyboard/`
- Loop Wrapper — `tools/loop-wrapper/`
- Message Event — `tools/message-event/`
- Storage — `tools/storage/`
- Template — `tools/template/`
- Uploaders — `tools/uploaders/`
- VKScript — `tools/vkscript/`
- Waiter Machine — `tools/waiter-machine/` (см. [04-states-waiter.md](04-states-waiter.md))
