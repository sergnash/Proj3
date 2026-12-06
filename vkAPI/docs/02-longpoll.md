# 02. Long Poll API (Polling)

Источники:
- https://vkbottle.readthedocs.io/ru/latest/low-level/polling/
- https://vkbottle.readthedocs.io/ru/latest/high-level/bot/

## Общее

Библиотека использует `Polling` для реализации longpoll. Для ботов и юзеров созданы соответствующие поллинги (BotPolling / UserPolling), так как они разные. Можно написать свой поллинг на основе абстрактного `ABCPolling`.

## Запуск Long Poll через Bot

Из документации `high-level/bot/`:

### `bot.run_polling()`
Асинхронный запуск longpoll.

### `bot.run_forever()`
Синхронный запуск longpoll. Добавляет `run_polling` в таски `bot.loop_wrapper` и вызывает `bot.loop_wrapper.run()`.

Пример:

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")

@bot.on.message(text="Привет")
async def hi_handler(message: Message):
    users_info = await bot.api.users.get(message.from_id)
    await message.answer("Привет, {}".format(users_info[0].first_name))

bot.run_forever()
```

Примечание из туториала: «Если бы была создана асинхронная [среда], вы бы могли использовать `await run_polling()`».

Если бот не получает события — проверьте в настройках группы:
- включён Long Poll;
- отмечены нужные события (например, новые сообщения);
- стабильная версия API **5.131**.

## Методы Polling (API интерфейса)

| Метод | Назначение |
|-------|------------|
| `get_server` | Получает сервер для поллинга и возвращает его |
| `get_event` | Получает сервер из `get_server` в параметр и делает долгий POST-реквест |
| `listen` | Асинхронный итератор (используется с `async with`). Генерирует приходящие ивенты |
| `construct` | Принимает API (для конструирования поллинга с обновлённым API при каждом вызове). Возвращает собственный инстанс, может использоваться в билдер-интерфейсе |

## Стандартные параметры BotPolling / UserPolling

- **api** — если не указано, будет получено в `listen`
- **group_id** / **user_id** — если не указано, будет получено в `listen`
- **wait** — лимит секунд, после которого ВК принудительно возвращает ответ на долгий реквест (даже если нет обновлений)
- **rps_delay** — если не указано, задержка равна 0

## Кастомный поллинг

Кастомный поллинг должен унаследовать `ABCPolling` и имплементировать вышеупомянутые методы (`get_server`, `get_event`, `listen`, `construct`).

## Callback API (альтернатива Long Poll)

Функции `Bot` для Callback API:

- `bot.setup_webhook()` — устанавливает сервер для Callback API в сообщество
- `bot.process_event(event)` — передаёт полученное событие в роутер для обработки

Подробнее: [09-tools.md](09-tools.md) и https://vkbottle.readthedocs.io/ru/latest/tutorial/callback-bot/

## Multibot (несколько Long Poll)

```python
run_multibot(bot, apis, polling_type=BotPolling)
```

`run_multibot` добавляет `run_polling` в таски и запускает eventloop; импортируется из `vkbottle.bot`.
Основному боту токен для создания API не нужен. `apis` — любой итерируемый объект; `polling_type` — если кастомизируете поллинг.

Подробнее: [09-tools.md](09-tools.md).

## Связанные атрибуты Bot

- `bot.polling` — Polling (см. low-level/polling)
- `bot.callback` — Callback (см. low-level/callback)
- `bot.loop_wrapper` — Loop Wrapper (см. tools/loop-wrapper)
