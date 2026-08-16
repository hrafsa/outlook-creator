import os
import sys
import time
from core.config import Config
from core.ui import CLI
from core.storage import AccountStorage
from core.logger import AccountLogger
from services.chatgpt import register_chatgpt_with_2fa

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def process_temporary_accounts():
    """
    Membaca semua akun di temporary_account.txt dan mendaftarkannya ke ChatGPT + aktivasi 2FA.
    Akun yang berhasil langsung dipindahkan ke account.txt.
    """
    AccountStorage.init()
    accounts = AccountStorage.get_temporary_accounts()

    if not accounts:
        CLI.info("Tidak ada akun di temporary_account.txt yang menunggu registrasi ChatGPT.")
        return

    CLI.info(f"Ditemukan {len(accounts)} akun di temporary_account.txt. Memulai pemrosesan...")

    success_count = 0
    fail_count = 0

    for idx, acc in enumerate(accounts, 1):
        email = acc["email"]
        password = acc["password"]

        CLI.step(idx, len(accounts), "Memproses Registrasi ChatGPT dari Temporary", f"Email: {email}")
        logger = AccountLogger(email)
        logger.log("TEMP_GPT_START", f"Memulai registrasi ChatGPT untuk akun temporary {email}...")

        # Ambil session cookies dari sessions/ jika ada
        cookies = AccountStorage.get_session_cookies(email)

        gpt_res = register_chatgpt_with_2fa(email, password, cookies=cookies, proxy=None, logger=logger)

        if gpt_res.get("success"):
            secret_2fa = gpt_res.get("secret_2fa", "")
            
            # Pindahkan ke account.txt resmi
            AccountStorage.save_account(
                email=email,
                password=password,
                outlook_status="ACTIVE",
                gpt_status="ACTIVE",
                gpt_2fa_secret=secret_2fa,
                cookies=cookies
            )
            AccountStorage.remove_temporary_account(email)
            
            logger.complete({
                "Outlook Status": "ACTIVE",
                "ChatGPT Status": "ACTIVE",
                "ChatGPT 2FA Secret": secret_2fa
            })

            CLI.success(f"Akun {email} berhasil didaftarkan ke ChatGPT & dipindahkan ke account.txt!")
            success_count += 1
        else:
            CLI.error(f"Akun {email} gagal didaftarkan ke ChatGPT. Tetap berada di temporary_account.txt.")
            fail_count += 1

        time.sleep(2)

    CLI.info(f"Pemrosesan selesai. Berhasil: {success_count}, Gagal: {fail_count}")

if __name__ == "__main__":
    process_temporary_accounts()
