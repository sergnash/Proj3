# Документация vkbottle (сборка с официального сайта)

Локальная выжимка ключевых моментов документации [vkbottle](https://vkbottle.readthedocs.io/ru/latest/) — асинхронного Python-фреймворка для ботов ВКонтакте.
Все примеры кода взяты с официального сайта, ничего не придумывалось.

## Разделы

| Файл | Тема | Источник |
|------|------|----------|
| [01-getting-started.md](01-getting-started.md) | Первый бот, работа с API, токены | `tutorial/first-bot/`, `low-level/api/` |
| [02-longpoll.md](02-longpoll.md) | **Long Poll API** — запуск и настройка | `low-level/polling/`, `high-level/bot/` |
| [03-handlers-rules.md](03-handlers-rules.md) | Хендлеры, правила (rules), labeler | `high-level/handling/handler/`, `rules/`, `tutorial/rules/`, `bot/labeler/` |
| [04-states-waiter.md](04-states-waiter.md) | State Dispenser и Waiter Machine | `high-level/handling/state-dispenser/`, `tools/waiter-machine/` |
| [05-middleware-return.md](05-middleware-return.md) | Мидлвари и Return-менеджеры | `high-level/handling/middleware/`, `return-manager/`, `tutorial/middlewares-return-managers/` |
| [06-keyboards-attachments.md](06-keyboards-attachments.md) | Клавиатуры, вложения, шаблоны, форматирование | `tutorial/keyboards-attachments/`, `tools/keyboard/`, `tools/formatting/`, `tools/message-event/` |
| [07-code-separation.md](07-code-separation.md) | Разделение кода на модули | `tutorial/code-separation/` |
| [08-error-handling.md](08-error-handling.md) | Обработка ошибок VK API | `tutorial/error-handling/` |
| [09-tools.md](09-tools.md) | Uploaders, Multibot, Callback API, прочее | `tools/uploaders/`, `high-level/bot/multibot/`, `tutorial/callback-bot/`, `high-level/user/` |
| [10-faq.md](10-faq.md) | FAQ: asyncio, токены, request и др. | `tutorial/faq/` |

## Быстрая навигация по сайту-источнику

- Хаб: https://vkbottle.readthedocs.io/ru/latest/
- Туториал: https://vkbottle.readthedocs.io/ru/latest/tutorial/
- High-level: https://vkbottle.readthedocs.io/ru/latest/high-level/
- Low-level: https://vkbottle.readthedocs.io/ru/latest/low-level/
- Tools: https://vkbottle.readthedocs.io/ru/latest/tools/
- **Polling (Long Poll)**: https://vkbottle.readthedocs.io/ru/latest/low-level/polling/

## Структура сайта (по sitemap)

```
tutorial/          — first-bot, rules, keyboards-attachments, code-separation,
                     error-handling, middlewares-return-managers, callback-bot, faq
high-level/        — bot (labeler, blueprint, multibot), user,
                     handling (handler, view, router, return-manager,
                     state-dispenser, middleware, rules)
low-level/         — api (validators, token-generator), polling, callback,
                     http-client, exception_handling
tools/             — auth, formatting, keyboard, loop-wrapper, message-event,
                     storage, template, uploaders, vkscript, waiter-machine
modules/           — кастомизация зависимостей
whats_new/         — 4.0, 4.1, 4.2, 4.3
```
