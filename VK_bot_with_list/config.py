from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MANAGER_PHONE = "+7 (999) 123-45-67"

VK_TOKEN = os.getenv("VK_TOKEN", "").strip()
VK_PROXY_URL = os.getenv("VK_PROXY_URL", "").strip() or None
