# 04. State Dispenser и Waiter Machine

Источники:
- https://vkbottle.readthedocs.io/ru/latest/high-level/handling/state-dispenser/
- https://vkbottle.readthedocs.io/ru/latest/tools/waiter-machine/

## State Dispenser

Нужен для ветвящейся системы по пользователю: сложное меню, квиз, игра — всё это стейты.

### Методы StateDispenser

| Метод | Описание |
|-------|----------|
| `get(peer_id)` | Возвращает `StatePeer` (если запись есть) или `None` |
| `set(peer_id, state)` | Делает запись |
| `delete(peer_id)` | Удаляет запись |

- Текущий стейт из объекта ивента: `event.state_peer.state`
- Ловить пользователей со стейтами — `StateRule` (шорткат `state=`)

### Пример

```python
from vkbottle import BaseStateGroup
from vkbottle.bot import Message, Bot

bot = Bot("t")

class SuperStates(BaseStateGroup):
    AWKWARD_STATE = "awkward"
    CONFIDENT_STATE = "confident"
    TERRIFYING_STATE = "terrifying"

@bot.on.message(state=SuperStates.AWKWARD_STATE)  # StateRule(SuperStates.AWKWARD_STATE)
async def awkward_handler(message: Message):
    await message.answer("oi awkward")

@bot.on.message(lev="/die")
async def die_handler(message: Message):
    await bot.state_dispenser.set(message.peer_id, SuperStates.AWKWARD_STATE)
    return "ok"

bot.run_forever()
```

### Payload в стейтах

`.set()` может принимать `**payload`, позже доступный как словарь из `message.state_peer.payload`:

```python
# ... In handler:
await bot.state_dispenser.set(message.peer_id, SuperStates.TERRIFYING_STATE, something=1)
# ... With state:
print(message.state_peer.payload["something"])  # 1
```

## Waiter Machine

Быстрые воронки без потери скоупа. В отличие от State Dispenser, состояния **никуда не сериализуются** — не подходит для сложных/долгих стейтов, где важна консистентность.

Простейший пример:

```python
from vkbottle.bot import Bot, Message
from vkbottle.tools import WaiterMachine

bot = Bot("...")
wm = WaiterMachine()

@bot.on.message(text="/wm")
async def greeting(message: Message):
    await message.answer("Как тебя зовут?")
    # Следующая строчка остановит выполнение хендлера,
    # и исполнение пойдет дальше только когда будет получено
    # сообщение соответствующее заданным правилам
    # (в данном случае просто от того же пользователя)
    m, _ = await wm.wait(bot.on.message_view, message)
    await message.answer(f"Привет, {m.text.capitalize()}! Будем знакомы.")

bot.run_forever()
```

`.wait` возвращает tuple:
1. Объект события, разрешившего ожидание (`Message`)
2. Контекст, сформированный при обработке события

### Правила и default_behaviour

```python
await message.answer("Напиши мне твой номер телефона")
m, ctx = await wm.wait(bot.on.message_view, message, RegexRule(PHONE_NUMBER_REGEX), default_behaviour="Неверный формат, напиши еще раз в правильном формате")
```

- `default_behaviour` — Callable (приходит событие) **или** любой объект, который уйдёт в return manager привязанного к активному view (в примере — строка-ответ сообщением).
- `expiration` — `timedelta` или `int` (секунды): если ивент придёт позже `start_ts + expiration`, вызовется drop, и ивент обработается в обычном view.
- `.drop()` — сброс ожидания ивента по идентификатору.

## Как выбрать

| Задача | Инструмент |
|--------|------------|
| Долгие/важные стейты, сериализация, консистентность | State Dispenser |
| Короткие диалоги-воронки «задать вопрос → дождаться ответа» | Waiter Machine |
