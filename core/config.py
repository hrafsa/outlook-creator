import os
import json
import random
import string
import secrets

CONFIG_PATH = "config.json"

def load_json_config():
    default_config = {
        "PROXY": False,
        "GPT_REGISTER": True,
        "GPT_HEADLESS": False,
        "OUTLOOK_HEADLESS": False,
        "EMAIL_DOMAIN": "hotmail.com",
        "EMAIL_PREFIX": "user_",
        "ACCOUNT_COUNT": 1,
        "WINDOW_TASK": 1
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                default_config.update(data)
        except Exception:
            pass
    return default_config

_cfg = load_json_config()

class Config:
    PROXY_ENABLED = bool(_cfg.get("PROXY", False))
    GPT_REGISTER_ENABLED = bool(_cfg.get("GPT_REGISTER", True))
    GPT_HEADLESS = bool(_cfg.get("GPT_HEADLESS", False))
    OUTLOOK_HEADLESS = bool(_cfg.get("OUTLOOK_HEADLESS", False))
    EMAIL_DOMAIN = str(_cfg.get("EMAIL_DOMAIN", "hotmail.com")).strip().lstrip("@")
    EMAIL_PREFIX = str(_cfg.get("EMAIL_PREFIX", "user_")).strip()
    ACCOUNT_COUNT = max(1, int(_cfg.get("ACCOUNT_COUNT", 1)))
    WINDOW_TASK = max(1, int(_cfg.get("WINDOW_TASK", 1)))
    
    PROXY_FILE = "proxy.txt"
    ACCOUNT_FILE = "account.txt"
    LOGS_DIR = "logs"
    SESSIONS_DIR = "sessions"

    @classmethod
    def reload(cls):
        cfg = load_json_config()
        cls.PROXY_ENABLED = bool(cfg.get("PROXY", False))
        cls.GPT_REGISTER_ENABLED = bool(cfg.get("GPT_REGISTER", True))
        cls.GPT_HEADLESS = bool(cfg.get("GPT_HEADLESS", False))
        cls.OUTLOOK_HEADLESS = bool(cfg.get("OUTLOOK_HEADLESS", False))
        cls.EMAIL_DOMAIN = str(cfg.get("EMAIL_DOMAIN", "hotmail.com")).strip().lstrip("@")
        cls.EMAIL_PREFIX = str(cfg.get("EMAIL_PREFIX", "user_")).strip()
        cls.ACCOUNT_COUNT = max(1, int(cfg.get("ACCOUNT_COUNT", 1)))
        cls.WINDOW_TASK = max(1, int(cfg.get("WINDOW_TASK", 1)))

    @staticmethod
    def get_random_proxy():
        if not Config.PROXY_ENABLED:
            return None

        if not os.path.exists(Config.PROXY_FILE):
            return None

        proxies = []
        with open(Config.PROXY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    parts = line.split(":")
                    if len(parts) == 4:
                        host, port, user, pwd = parts
                        proxies.append({
                            "server": f"http://{host}:{port}",
                            "username": user,
                            "password": pwd
                        })

        if not proxies:
            return None

        return random.choice(proxies)

    @staticmethod
    def generate_random_email(prefix=None, domain=None, length=10):
        if prefix is None:
            prefix = Config.EMAIL_PREFIX
        if domain is None:
            domain = Config.EMAIL_DOMAIN
        chars = string.ascii_lowercase + string.digits
        rand_str = ''.join(secrets.choice(chars) for _ in range(length))
        return f"{prefix}{rand_str}@{domain}"

    @staticmethod
    def generate_random_password(length=12):
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        while True:
            pwd = ''.join(secrets.choice(chars) for _ in range(length))
            if (any(c.islower() for c in pwd) and 
                any(c.isupper() for c in pwd) and 
                any(c.isdigit() for c in pwd) and 
                any(c in "!@#$%^&*" for c in pwd)):
                return pwd
