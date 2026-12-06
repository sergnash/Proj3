from __future__ import annotations

from catalog import SERVICES, Service
from config import MANAGER_PHONE

BTN_SERVICES = "📄 Услуги"
BTN_PRICE = "💰 Прайс-лист"
BTN_CONTACT = "📞 Связаться с менеджером"
BTN_MENU = "🏠 Главное меню"
BTN_BACK = "⬅ Назад"

WELCOME_TEXT = (
    "Добро пожаловать в детейлинг-центр «Наш детейлинг»!\n"
    "Выберите интересующий раздел:"
)
SERVICES_PROMPT = "Выберите услугу:"
HELP_TEXT = (
    f"{WELCOME_TEXT}\n\n"
    "Используйте кнопки ниже или команды /услуги, /прайс"
)
FALLBACK_TEXT = (
    "Извините, я не понял сообщение.\n"
    "Используйте кнопки ниже или команды /услуги и /прайс."
)
CONTACT_TEXT = (
    "Наш менеджер ответит вам в ближайшее время.\n\n"
    f"Телефон: {MANAGER_PHONE}\n"
    "Или просто напишите в сообщения сообщества."
)


def _as_sentence(text: str) -> str:
    return text if text.endswith((".", "!", "?")) else f"{text}."


def format_service(service: Service) -> str:
    return (
        f"{service.title}\n\n"
        f"Стоимость: {service.price_text}\n\n"
        f"{_as_sentence(service.description)}"
    )


def format_price_list() -> str:
    lines = ["💰 Прайс-лист", ""]
    lines.extend(f"{service.title} — {service.price_text}" for service in SERVICES.values())
    return "\n".join(lines)
