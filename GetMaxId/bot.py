from __future__ import annotations

import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://platform-api2.max.ru"
POLL_TIMEOUT = 30
MIN_SEND_INTERVAL = 0.55
CERT_DIR = os.path.dirname(os.path.abspath(__file__))


def build_ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    for name in ("russian_trusted_root_ca.cer", "russian_trusted_sub_ca.cer"):
        path = os.path.join(CERT_DIR, name)
        if os.path.exists(path):
            context.load_verify_locations(path)
    return context


class ApiError(Exception):
    def __init__(self, status: int, payload: dict):
        self.status = status
        self.payload = payload
        super().__init__(f"HTTP {status}: {payload}")


def load_env(path: str | None = None) -> None:
    path = path or os.path.join(CERT_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, "rb") as file:
        raw = file.read()
    for encoding in ("utf-8-sig", "cp1251"):
        try:
            content = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        content = raw.decode("utf-8", errors="replace")

    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_token() -> str:
    if len(sys.argv) > 1:
        return sys.argv[1].strip()
    load_env()
    token = os.environ.get("MAX_BOT_TOKEN", "").strip()
    if token:
        return token
    return input("Введите токен бота: ").strip()


class MaxBot:
    def __init__(self, token: str):
        self.token = token
        self.marker = None
        self.ssl_context = build_ssl_context()
        self._last_sent: dict[int, float] = {}

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        body: dict | None = None,
        timeout: int = 30,
    ) -> tuple[int, dict]:
        url = f"{API_BASE}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"

        headers = {"Authorization": self.token}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(
                request, timeout=timeout, context=self.ssl_context
            ) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as exc:
            status, raw = exc.code, exc.read()

        if status == 401:
            raise SystemExit("Ошибка авторизации: неверный или отозванный токен.")

        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            payload = {}
        return status, payload

    def get_me(self) -> dict:
        status, payload = self._request("GET", "/me")
        if status != 200:
            raise ApiError(status, payload)
        return payload

    def register_commands(self) -> None:
        status, payload = self._request(
            "PATCH",
            "/me/commands",
            body={
                "commands": [
                    {"name": "start", "description": "Показать мой ID"},
                ]
            },
        )
        if status != 200:
            raise ApiError(status, payload)

    def get_updates(self) -> list[dict]:
        params: dict = {"timeout": POLL_TIMEOUT, "limit": 100}
        if self.marker is not None:
            params["marker"] = self.marker
        status, payload = self._request(
            "GET", "/updates", params=params, timeout=POLL_TIMEOUT + 30
        )
        if status != 200:
            raise ApiError(status, payload)
        marker = payload.get("marker")
        if marker is not None:
            self.marker = marker
        return payload.get("updates") or []

    def send_text(
        self, text: str, user_id: int | None = None, chat_id: int | None = None
    ) -> None:
        key = chat_id if chat_id is not None else user_id
        if key is not None:
            elapsed = time.monotonic() - self._last_sent.get(key, 0.0)
            if elapsed < MIN_SEND_INTERVAL:
                time.sleep(MIN_SEND_INTERVAL - elapsed)

        params: dict = {}
        if user_id is not None:
            params["user_id"] = user_id
        if chat_id is not None:
            params["chat_id"] = chat_id

        status, payload = self._request(
            "POST", "/messages", params=params, body={"text": text}
        )
        if key is not None:
            self._last_sent[key] = time.monotonic()

        if status == 429:
            print("Превышен лимит сообщений (429), повтор позже.")
            time.sleep(1)
            return
        if status == 403:
            print("Нет доступа: пользователь остановил бота или бот не администратор чата.")
            return
        if status != 200:
            raise ApiError(status, payload)
        print(f"Ответ отправлен: user_id={user_id}, chat_id={chat_id}")

    @staticmethod
    def id_reply(user_id: int) -> str:
        return f"Ваш идентификатор (ID): {user_id}"

    @staticmethod
    def greeting(user: dict) -> str:
        name = user.get("first_name")
        user_id = user.get("user_id")
        if name:
            return f"Привет, {name}! Ваш идентификатор (ID): {user_id}"
        return f"Привет! Ваш идентификатор (ID): {user_id}"

    @staticmethod
    def is_start_command(text: str) -> bool:
        parts = text.strip().split(maxsplit=1)
        if not parts:
            return False
        command = parts[0].lower()
        if "@" in command:
            command = command.split("@", 1)[0]
        return command in ("/start", "start")

    def handle_update(self, update: dict) -> None:
        update_type = update.get("update_type")

        if update_type == "bot_started":
            user = update.get("user") or {}
            user_id = user.get("user_id")
            if user_id:
                self.send_text(self.greeting(user), user_id=user_id)
            return

        if update_type != "message_created":
            return

        message = update.get("message") or {}
        sender = message.get("sender") or {}
        user_id = sender.get("user_id")
        if not user_id:
            print(f"Пропуск: нет sender.user_id, ключи обновления: {sorted(update.keys())}")
            return
        if sender.get("is_bot"):
            print("Пропуск: сообщение от бота")
            return

        body = message.get("body") or {}
        text = body.get("text") or ""
        reply = self.greeting(sender) if self.is_start_command(text) else self.id_reply(user_id)

        recipient = message.get("recipient") or {}
        if recipient.get("chat_type") == "dialog":
            self.send_text(reply, user_id=user_id)
        else:
            chat_id = recipient.get("chat_id")
            if chat_id:
                self.send_text(reply, chat_id=chat_id)

    def run(self) -> None:
        print("Ожидание сообщений... (Ctrl+C для остановки)")
        while True:
            try:
                updates = self.get_updates()
            except ApiError as exc:
                print(f"Ошибка API: {exc}. Повтор через 3 секунды...")
                time.sleep(3)
                continue
            except OSError as exc:
                print(f"Сетевая ошибка: {exc}. Повтор через 3 секунды...")
                time.sleep(3)
                continue

            for update in updates:
                update_type = update.get("update_type")
                text = (((update.get("message") or {}).get("body") or {}).get("text")) or ""
                print(f"Событие: {update_type}" + (f", текст: {text!r}" if text else ""))
                try:
                    self.handle_update(update)
                except ApiError as exc:
                    print(f"Не удалось отправить ответ: {exc}")
                except OSError as exc:
                    print(f"Не удалось отправить ответ: {exc}")


def main() -> None:
    token = load_token()
    if not token:
        raise SystemExit("Токен не указан.")

    bot = MaxBot(token)
    try:
        me = bot.get_me()
    except ApiError as exc:
        raise SystemExit(f"Не удалось подключиться к API MAX: {exc}")
    except OSError as exc:
        raise SystemExit(f"Не удалось подключиться к API MAX: {exc}")

    print(f"Бот запущен: {me.get('name')} (@{me.get('username')}), id={me.get('user_id')}")

    try:
        bot.register_commands()
        print("Команда /start зарегистрирована в MAX.")
    except (ApiError, OSError) as exc:
        print(f"Не удалось зарегистрировать команды: {exc}")

    try:
        bot.run()
    except KeyboardInterrupt:
        print("\nБот остановлен.")


if __name__ == "__main__":
    main()
