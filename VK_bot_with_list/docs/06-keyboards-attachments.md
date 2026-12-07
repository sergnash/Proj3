# 06. Клавиатуры, вложения, шаблоны, форматирование, callback-кнопки

Источники:
- https://vkbottle.readthedocs.io/ru/latest/tutorial/keyboards-attachments/
- https://vkbottle.readthedocs.io/ru/latest/tools/keyboard/
- https://vkbottle.readthedocs.io/ru/latest/tools/formatting/
- https://vkbottle.readthedocs.io/ru/latest/tools/message-event/

## Клавиатура (Keyboard)

`Keyboard` принимает `one_time` и `inline` (описание — в документации ВК).
Методы: `add(action, color)`, `row()`, `get_json()`.

```python
from vkbottle import Keyboard
```

### Создание

```python
from vkbottle import Keyboard, KeyboardButtonColor, Text

keyboard = Keyboard(one_time=True, inline=False)
# О параметрах one_time и inline вы можете прочитать в документации к апи вконтакте
keyboard.add(Text("Кнопка 1"), color=KeyboardButtonColor.POSITIVE)
# Первая строка (ряд) добавляется автоматически
keyboard.row()  # Переходим на следующую строку
keyboard.add(Text("Кнопка 2"))
keyboard.add(Text("Кнопка 3", payload={"command": 3}))
```

Отправка:

```python
await message.answer(message="Смотри сколько кнопок!!", keyboard=keyboard.get_json())
```

### Builder-интерфейс

```python
from vkbottle import Keyboard, KeyboardButtonColor, Text

# ...
keyboard = (
    Keyboard(one_time=True, inline=False)
    .add(Text("Кнопка 1"), color=KeyboardButtonColor.POSITIVE)
    .row()
    .add(Text("Кнопка 2"))
    .add(Text("Кнопка 3", payload={"command": 3}))
).get_json()

await message.answer(
    message="Смотри сколько кнопок!!",
    keyboard=keyboard
)
```

Удалить клавиатуру у пользователя — отправить `EMPTY_KEYBOARD`.

Actions: `Text`, `OpenLink`, `Location`, `VKApps`, `Callback` и др.

Статичную клавиатуру можно создать один раз (внутри `json.dumps`), чтобы не преобразовывать каждый раз.

Пример из туториала (без get_json, передача объекта):

```python
keyboard = ...  # see examples above

@bot.on.message()
async def send_keyboard(message):
    await message.answer("Here is your keyboard!", keyboard=keyboard)
```

## Вложения

### Уже есть ссылка на вложение (`"type{OWNER_ID}_{ITEM_ID}"`)

```python
attachment = ... # see example above

@bot.on.message
async def send_attachment(message):
    await message.answer("See that attachment!", attachment=attachment)
```

### Динамическая загрузка (uploader)

```python
uploader = AnyUploader(bot.api)  # see uploaders types in "Uploaders documentation" above

@bot.on.message()
async def send_attachment(message):
    attachment = await uploader.upload("path/to/file")
    await message.answer("See that attachment!", attachment=attachment)
```

Список аплоадеров — [09-tools.md](09-tools.md).

## Шаблоны (карусель)

```python
from vkbottle.tools import template_gen, TemplateElement

my_template = template_gen(TemplateElement(...), TemplateElement(...), TemplateElement(...))
```

`TemplateElement` — поля соответствуют документации ВК; `template_gen` создаёт готовый JSON.

Отправка:

```python
my_template = ...  # see example above

@bot.on.message()
async def send_template(message):
    await message.answer("Sending template...", template=my_template)
```

## Форматирование текста

`Formatter` наследует `str`, методы `format` / `format_map`:

```python
from vkbottle.tools.formatting import Formatter
```

Типы: `bold`, `italic`, `url`, `underline` (функции с такими же именами импортируются из `vkbottle.tools.formatting`).

```python
Formatter("Hi, {}.").format("Alex")  # Hi, Alex.
Formatter("Hi, {name}.").format(name="Maria")  # Hi, Maria.
```

Идентификаторы форматирования:

```python
Formatter("{:bold}, nice formatting!").format("Wow")  # Wow, nice formatting!
Formatter("{framework:italic} has been around for over 5 years!").format(framework="vkbottle")  # vkbottle has been around for over 5 years!
```

Объединение через `+`:

```python
Formatter("Very cool {:bold+italic} ^_^").format("bold-italic message")  # Very cool bold-italic message ^_^
```

`format_map`:

```python
Formatter("My bestie is {bestie:underline}").format_map({"bestie": "telegrinder")  # My bestie is telegrinder
```

Свойства JSON: `format_data` — `{"version": ..., "items": [...]}`, `raw_format_data` — сырой объект (для `messages.send` и т.п.).

Класс `Format`, функции-форматирование:

```python
from vkbottle.tools.formatting import Format

bold("Hello, ") + italic("World!")  # Hello, World! ('Hello, ' is bold, 'World!' is italic)
"Hello, " + italic("World!")  # Hello, World! ('World!' is italic)
bold("Hello") + ", " + italic("World!")  # Hello, World! ('Hello' is bold, 'World!' is italic)
bold("vkbottle documentation:") + " " + url(italic("click me"), href="vkbottle.readthedocs.io/ru/latest")  # vkbottle documentation: click me ('click me' has an url)
```

`Format.as_data` / `as_raw_data` — JSON.

С `answer()`:

```python
await message.answer(Formatter("Hello, {:bold}!").format("World"))
await message.answer(underline(bold("Hello") + ", " + italic("World!")))
```

## Callback-кнопки (MessageEvent)

```python
from vkbottle import GroupEventType
from vkbottle.bot import MessageEvent

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=MessageEvent)
async def handle_message_event(event: MessageEvent):
    await event.show_snackbar("Сейчас я исчезну")
```

- Никакого `object` — всё в `event`, вместе с `group_id`
- Поддержка всех генераторов event-data
- Поддержка рулзов по `payload`
- Есть `message_edit` и `message_send`

Старый способ:

```python
from vkbottle import GroupEventType, GroupTypes, ShowSnackbarEvent

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=GroupTypes.MessageEvent)
async def handle_message_event(event: GroupTypes.MessageEvent):
    await event.ctx_api.messages.send_message_event_answer(
        event_id=event.object.event_id,
        user_id=event.object.user_id,
        peer_id=event.object.peer_id,
        event_data=ShowSnackbarEvent(text="Сейчас я исчезну").model_dump_json(),
    )
```
