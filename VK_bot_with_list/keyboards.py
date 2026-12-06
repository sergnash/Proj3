from __future__ import annotations

from typing import Any

from vkbottle import Keyboard, KeyboardButtonColor, Text

import messages
from catalog import SERVICES

PAYLOAD_START: dict[str, Any] = {"command": "start"}
PAYLOAD_SERVICES: dict[str, Any] = {"cmd": "services"}
PAYLOAD_PRICE: dict[str, Any] = {"cmd": "price"}
PAYLOAD_CONTACT: dict[str, Any] = {"cmd": "contact"}
PAYLOAD_MENU: dict[str, Any] = {"cmd": "menu"}
PAYLOAD_BACK: dict[str, Any] = {"cmd": "back"}


def service_payload(service_id: str) -> dict[str, str]:
    return {"cmd": f"service_{service_id}"}


def main_menu() -> Keyboard:
    return (
        Keyboard(one_time=False, inline=False)
        .add(
            Text(messages.BTN_SERVICES, payload=PAYLOAD_SERVICES),
            color=KeyboardButtonColor.PRIMARY,
        )
        .row()
        .add(
            Text(messages.BTN_PRICE, payload=PAYLOAD_PRICE),
            color=KeyboardButtonColor.SECONDARY,
        )
        .add(
            Text(messages.BTN_CONTACT, payload=PAYLOAD_CONTACT),
            color=KeyboardButtonColor.POSITIVE,
        )
    )


def services_menu() -> Keyboard:
    keyboard = Keyboard(one_time=False, inline=False)
    for index, service in enumerate(SERVICES.values()):
        if index and index % 2 == 0:
            keyboard.row()
        keyboard.add(
            Text(service.button_text, payload=service_payload(service.id)),
            color=KeyboardButtonColor.SECONDARY,
        )
    keyboard.row().add(
        Text(messages.BTN_MENU, payload=PAYLOAD_MENU),
        color=KeyboardButtonColor.PRIMARY,
    )
    return keyboard


def service_nav() -> Keyboard:
    return (
        Keyboard(one_time=False, inline=False)
        .add(
            Text(messages.BTN_BACK, payload=PAYLOAD_BACK),
            color=KeyboardButtonColor.SECONDARY,
        )
        .add(
            Text(messages.BTN_MENU, payload=PAYLOAD_MENU),
            color=KeyboardButtonColor.PRIMARY,
        )
    )


def price_keyboard() -> Keyboard:
    return Keyboard(one_time=False, inline=False).add(
        Text(messages.BTN_MENU, payload=PAYLOAD_MENU),
        color=KeyboardButtonColor.PRIMARY,
    )
