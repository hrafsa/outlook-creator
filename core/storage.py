import os
import json
import threading
from datetime import datetime

class AccountStorage:
    ACCOUNT_FILE = "account.txt"
    TEMP_ACCOUNT_FILE = "temporary_account.txt"
    SESSIONS_DIR = "sessions"
    _lock = threading.Lock()

    @classmethod
    def init(cls):
        with cls._lock:
            os.makedirs(cls.SESSIONS_DIR, exist_ok=True)
            if not os.path.exists(cls.ACCOUNT_FILE) or os.path.getsize(cls.ACCOUNT_FILE) == 0:
                with open(cls.ACCOUNT_FILE, "w", encoding="utf-8") as f:
                    f.write("# FORMAT: EMAIL | PASSWORD | OUTLOOK_STATUS | CHATGPT_STATUS | CHATGPT_2FA_SECRET | CREATED_AT\n")
            
            if not os.path.exists(cls.TEMP_ACCOUNT_FILE) or os.path.getsize(cls.TEMP_ACCOUNT_FILE) == 0:
                with open(cls.TEMP_ACCOUNT_FILE, "w", encoding="utf-8") as f:
                    f.write("# TEMPORARY ACCOUNTS (OUTLOOK READY, PENDING CHATGPT REGISTRATION)\n# FORMAT: EMAIL | PASSWORD | CREATED_AT\n")

    @classmethod
    def save_temporary_account(cls, email: str, password: str, cookies: list = None):
        """Menyimpan akun ke temporary_account.txt dan sessions/."""
        cls.init()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{email} | {password} | {timestamp}\n"
        
        with cls._lock:
            existing = cls.get_temporary_accounts()
            if not any(a["email"] == email for a in existing):
                with open(cls.TEMP_ACCOUNT_FILE, "a", encoding="utf-8") as f:
                    f.write(line)

        if cookies:
            cls.save_session(email, password, cookies, timestamp)

    @classmethod
    def remove_temporary_account(cls, email: str):
        """Menghapus akun dari temporary_account.txt setelah berhasil didaftarkan ke ChatGPT."""
        with cls._lock:
            if not os.path.exists(cls.TEMP_ACCOUNT_FILE):
                return
            with open(cls.TEMP_ACCOUNT_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            new_lines = []
            for line in lines:
                if line.strip() and not line.startswith("#"):
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 1 and parts[0] == email:
                        continue
                new_lines.append(line)

            with open(cls.TEMP_ACCOUNT_FILE, "w", encoding="utf-8") as f:
                f.writelines(new_lines)

    @classmethod
    def get_temporary_accounts(cls) -> list:
        """Mengambil daftar akun yang ada di temporary_account.txt."""
        cls.init()
        accounts = []
        if not os.path.exists(cls.TEMP_ACCOUNT_FILE):
            return accounts
            
        with open(cls.TEMP_ACCOUNT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 2:
                        accounts.append({
                            "email": parts[0],
                            "password": parts[1],
                            "created_at": parts[2] if len(parts) > 2 else ""
                        })
        return accounts

    @classmethod
    def save_session(cls, email: str, password: str, cookies: list, timestamp: str = None):
        """Menyimpan session cookies JSON terpisah."""
        if not timestamp:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        safe_email = email.replace("@", "_at_").replace(".", "_")
        session_path = os.path.join(cls.SESSIONS_DIR, f"{safe_email}.json")
        with cls._lock:
            with open(session_path, "w", encoding="utf-8") as sf:
                json.dump({
                    "email": email,
                    "password": password,
                    "created_at": timestamp,
                    "cookies": cookies
                }, sf, indent=2, ensure_ascii=False)

    @classmethod
    def get_session_cookies(cls, email: str) -> list:
        """Mengambil session cookies dari folder sessions/ jika ada."""
        safe_email = email.replace("@", "_at_").replace(".", "_")
        session_path = os.path.join(cls.SESSIONS_DIR, f"{safe_email}.json")
        if os.path.exists(session_path):
            try:
                with open(session_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("cookies", [])
            except Exception:
                pass
        return []

    @classmethod
    def save_account(cls, email: str, password: str, outlook_status: str = "ACTIVE", gpt_status: str = "N/A", gpt_2fa_secret: str = "", cookies: list = None):
        cls.init()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        secret = gpt_2fa_secret if gpt_2fa_secret else "NONE"
        
        # Simpan line yang bersih dan mudah dibaca manusia
        line = f"{email} | {password} | {outlook_status} | {gpt_status} | {secret} | {timestamp}\n"
        with cls._lock:
            with open(cls.ACCOUNT_FILE, "a", encoding="utf-8") as f:
                f.write(line)

        # Simpan data session JSON terpisah
        if cookies:
            cls.save_session(email, password, cookies, timestamp)
