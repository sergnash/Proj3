# 10. FAQ (выжимка)

Источник: https://vkbottle.readthedocs.io/ru/latest/tutorial/faq/

## Asyncio: корутины и await

Coroutine — функция, вызываемая через `await`. Без `await` coroutine не выполнится:

```python
import asyncio

async def get_banana() -> str:
    return "banana"

async def main():
    print(get_banana())  # <coroutine object get_banana at 0x...>
    print(await get_banana())  # banana

asyncio.run(main())
```

`await` — только внутри `async`-функций.

## Блокировки

В async-коде «блокирующие» — IO-функции без `await`. Самая частая проблема — `time.sleep()`:

```python
# bad
time.sleep(10)
```

```python
# good
await asyncio.sleep(10)
```

`requests`, `urllib3`, `vk_api` — плохо для async; используйте `aiohttp` или встроенный `AiohttpClient`:

```python
# bad
async def send_httpbin_get() -> dict[str, Any]:
    r = requests.get('http://httpbin.org/get')
    if r.status_code == 200:
        js = r.model_dump_json()
        return js
```

```python
# good, recommended
# see https://vkbottle.rtfd.io/ru/latest/low-level/http-client/
from vkbottle.http import AiohttpClient

async def send_httpbin_get() -> dict[str, Any]:
    http_client = AiohttpClient()
    return await http_client.request_json('http://httpbin.org/get')
```

```python
# good
import aiohttp

async def send_httpbin_get() -> dict[str, Any]:
    async with aiohttp.ClientSession() as session:
        async with session.get('http://httpbin.org/get') as r:
            if r.status == 200:
                js = await r.json()
                return js
```

## Методы фреймворка

Все методы из официальной документации ВК; синтаксис/параметры/ошибки аналогичны, но в **snake_case**:

```python
from vkbottle.api import API

api = API("token")

# https://api.vk.ru/method/account.ban
await api.account.ban(owner_id=1)

# https://api.vk.ru/method/account.getBanned
await api.account.get_banned(offset=0, count=1)
```

Все методы, ответы и ошибки типизированы. Рекомендуется IDE с подсказками и тайпхинты.

## Токены

- Пользователь: https://vkhost.github.io
- Сообщество: [Чат-бот Быстрый старт](https://dev.vk.ru/api/bots/getting-started) — у бота не все методы доступны (см. картинку на странице FAQ).

## Метод, которого нет во фреймворке

`API.request`, `Bot.api.request`, `Message.ctx_api.request` — возвращают словарь JSON, не типизированный объект. См. [01-getting-started.md](01-getting-started.md).

## Pydantic ValidationError

Типы генерируются по официальной схеме https://github.com/VKCOM/vk-api-schema; схему могут обновить и валидация сломается. Попробуйте:

```
pip install git+https://github.com/vkbottle/types -U
```

Не помогло — issue в **vkbottle** (не types) или чат ВК/Телеграм.
