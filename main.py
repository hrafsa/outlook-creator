"""
Camoufox Outlook + ChatGPT Creator & 2FA Activator
===================================================
Script utama dengan dukungan Multi-Window / Multi-Threading (WINDOW_TASK)
dan pembuatan akun massal (ACCOUNT_COUNT).
"""

import sys
import random
import concurrent.futures
from faker import Faker
from core.config import Config
from core.ui import CLI
from core.logger import AccountLogger
from core.storage import AccountStorage
from services.outlook import create_outlook_account
from services.chatgpt import register_chatgpt_with_2fa

fake = Faker()

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def process_single_account(account_index: int, total_accounts: int):
    """Memproses pembuatan satu akun lengkap (Outlook + ChatGPT + 2FA)."""
    # 1. Generate Kredensial & Profil Lengkap
    email = Config.generate_random_email()
    password = Config.generate_random_password()
    first_name = fake.first_name()
    last_name = fake.last_name()
    
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    dob = (str(random.randint(1, 28)), random.choice(months), str(random.randint(1992, 2002)))
    dob_str = f"{dob[0]} {dob[1]} {dob[2]}"

    proxy = Config.get_random_proxy()

    # Tampilkan Tabel Profil Target
    CLI.print_target_profile(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        dob_str=dob_str
    )

    logger = AccountLogger(email)

    try:
        # 2. Buat Akun Outlook / Hotmail
        outlook_res = create_outlook_account(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            dob=dob,
            proxy=proxy,
            logger=logger
        )
        outlook_status = "ACTIVE" if outlook_res.get("success") else "FAILED"
        cookies = outlook_res.get("cookies", [])

        gpt_status = "N/A"
        gpt_2fa_secret = ""

        # 3. Penanganan Penyimpanan & Registrasi ChatGPT
        if Config.GPT_REGISTER_ENABLED:
            if outlook_res.get("success"):
                # Simpan ke temporary_account.txt terlebih dahulu
                AccountStorage.save_temporary_account(email, password, cookies=cookies)
                CLI.info(f"[{account_index}/{total_accounts}] Akun Outlook berhasil diamankan ke temporary_account.txt.")

                # Daftarkan ke ChatGPT secara Langsung (Direct, tanpa proxy)
                gpt_res = register_chatgpt_with_2fa(email, password, cookies=cookies, proxy=None, logger=logger)
                
                if gpt_res.get("success"):
                    gpt_status = "ACTIVE"
                    gpt_2fa_secret = gpt_res.get("secret_2fa", "")
                    
                    # Simpan ke account.txt resmi dan hapus dari temporary_account.txt
                    AccountStorage.save_account(
                        email=email,
                        password=password,
                        outlook_status=outlook_status,
                        gpt_status=gpt_status,
                        gpt_2fa_secret=gpt_2fa_secret,
                        cookies=cookies
                    )
                    AccountStorage.remove_temporary_account(email)
                    CLI.success(f"[{account_index}/{total_accounts}] Akun berhasil dipindahkan ke account.txt!")
                else:
                    gpt_status = "FAILED"
                    CLI.warning(f"[{account_index}/{total_accounts}] Pendaftaran ChatGPT gagal. Akun tetap tersimpan di temporary_account.txt.")
            else:
                gpt_status = "N/A"
        else:
            # Jika GPT_REGISTER = False, langsung simpan ke account.txt
            if outlook_res.get("success"):
                AccountStorage.save_account(
                    email=email,
                    password=password,
                    outlook_status=outlook_status,
                    gpt_status="N/A",
                    gpt_2fa_secret="",
                    cookies=cookies
                )

        # 4. Catat Selesai di File Log Akun
        logger.complete({
            "Outlook Status": outlook_status,
            "ChatGPT Status": gpt_status,
            "ChatGPT 2FA Secret": gpt_2fa_secret
        })

        # 5. Tampilkan Ringkasan di CLI
        CLI.print_account_summary(
            email=email,
            password=password,
            outlook_status=outlook_status,
            gpt_status=gpt_status,
            secret_2fa=gpt_2fa_secret
        )

        return {"email": email, "outlook": outlook_status, "gpt": gpt_status}

    except Exception as e:
        CLI.error(f"[{account_index}/{total_accounts}] Terjadi kesalahan saat memproses akun {email}: {e}")
        logger.log("FATAL_ERROR", str(e), "ERROR")
        return {"email": email, "outlook": "FAILED", "gpt": "FAILED", "error": str(e)}

def main():
    total_accounts = Config.ACCOUNT_COUNT
    concurrency = Config.WINDOW_TASK

    # 1. Tampilkan Banner Status Sistem
    CLI.print_banner(
        proxy_status=Config.PROXY_ENABLED,
        gpt_status=Config.GPT_REGISTER_ENABLED,
        outlook_headless=Config.OUTLOOK_HEADLESS,
        gpt_headless=Config.GPT_HEADLESS,
        account_count=total_accounts,
        window_task=concurrency
    )

    # 2. Eksekusi Single vs Multi-Threading
    if concurrency <= 1 or total_accounts <= 1:
        for idx in range(1, total_accounts + 1):
            CLI.info(f"▶ Memulai Akun {idx} dari {total_accounts}...")
            process_single_account(idx, total_accounts)
    else:
        CLI.info(f"🚀 Menjalankan {total_accounts} akun dengan {concurrency} window paralel simultaneously...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [
                executor.submit(process_single_account, idx, total_accounts)
                for idx in range(1, total_accounts + 1)
            ]
            for future in concurrent.futures.as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    CLI.error(f"Thread worker error: {e}")

    CLI.info("🏁 Seluruh proses pembuatan akun telah selesai!")

if __name__ == "__main__":
    main()
