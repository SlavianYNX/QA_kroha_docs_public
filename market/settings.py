"""Настройки фреймворка «Маркет»: конфиг, роли, браузер."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "retest_automation" / "config.yaml"
CFG = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))

BASE_URL = CFG["base_url"]
CATALOG_URL = CFG["catalog_url"]
ACCOUNT_URL = CFG["account_url"]
ADMIN_URL = BASE_URL.split("/index.php")[0] + "/admin.php"
VIEWPORT = CFG.get("viewport") or {"width": 1280, "height": 720}
HEADLESS = bool(CFG.get("headless", True))
TIMEOUT = int(CFG.get("timeout", 30000))

# Роли из документа «Маркет» -> аккаунты из config.yaml
ROLE_ACCOUNTS = {
    "S": "qa_order_seller",
    "B": "qa_order_buyer",
    "C": "masha",
    "moderator": "qa_moderator",
    "admin": "admin",
    "authorized": "authorized",
}

SELECTORS = CFG.get("selectors") or {}


def account(role: str) -> dict:
    """Вернуть {'login','password'} для роли S/B/C/moderator/admin."""
    key = ROLE_ACCOUNTS.get(role, role)
    try:
        return dict(CFG["accounts"][key])
    except KeyError as exc:
        raise KeyError(f"нет аккаунта {key!r} для роли {role!r}") from exc


def resolve_browser(name: str | None = None):
    """(key, engine, executable) с учётом MARKET_BROWSER / config."""
    key = (name or os.environ.get("MARKET_BROWSER")
           or os.environ.get("KROHA_BROWSER")
           or CFG.get("browser_default") or "chromium").strip().lower()
    browsers = CFG.get("browsers") or {}
    cfg = browsers.get(key) or {}
    engine = (cfg.get("engine") or ("firefox" if key == "firefox" else "chromium")).lower()
    exe = (cfg.get("executable") or "").strip() or None
    if key == "yandex" and not exe:
        exe = (CFG.get("browser_executable") or "").strip() or None
    return key, engine, exe
