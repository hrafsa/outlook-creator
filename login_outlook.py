import os
import sys
import time
from camoufox.sync_api import Camoufox
from camoufox import DefaultAddons
from core.config import Config
from core.ui import CLI
from core.storage import AccountStorage
from core.logger import AccountLogger

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def login_and_save_session(email: str, password: str):
    """
    Login ke akun Outlook/Hotmail yang sudah ada, menangani post-login bypass,
    mengambil cookies sesi aktif, dan menyimpannya ke account.txt & sessions/<email>.json.
    """
    CLI.print_banner()
    CLI.step(1, 2, "Login ke Akun Microsoft", f"Email: {email}")
    logger = AccountLogger(email)
    logger.log("LOGIN_START", f"Memulai login akun {email}...")

    proxy = Config.get_random_proxy()
    kwargs = {
        "headless": False,
        "locale": "en-US",
        "humanize": True,
        "exclude_addons": [DefaultAddons.UBO],
        "window": (1100, 800),
    }
    if proxy:
        kwargs["proxy"] = proxy
        kwargs["geoip"] = True

    with Camoufox(**kwargs) as browser:
        context = browser.new_context()
        page = context.new_page()

        CLI.info("Membuka halaman login Microsoft...")
        page.goto("https://login.live.com/", timeout=45000)
        time.sleep(2.5)

        # 1. Input Email
        email_inp = page.locator('input[type="email"], input[name="loginfmt"], #i0116')
        email_inp.first.wait_for(state="visible", timeout=20000)
        CLI.info(f"Memasukkan email ({email})...")
        email_inp.first.fill(email)
        time.sleep(0.5)
        page.locator('button[type="submit"], input[type="submit"], #idSIButton9').first.click()
        time.sleep(2.5)

        # 2. Input Password
        pwd_inp = page.locator('input[type="password"], input[name="passwd"], #i0118')
        pwd_inp.first.wait_for(state="visible", timeout=20000)
        CLI.info("Memasukkan password...")
        pwd_inp.first.fill(password)
        time.sleep(0.5)
        page.locator('button[type="submit"], input[type="submit"], #idSIButton9').first.click()
        time.sleep(3)

        # 3. Handle Post-Login (KMSI / Stay Signed In & Protect Account)
        for _ in range(10):
            # KMSI
            kmsi_btn = page.locator('#acceptButton, input[type="submit"][value="Yes"], button:has-text("Yes"), button[data-testid="primaryButton"]')
            if kmsi_btn.count() > 0 and kmsi_btn.first.is_visible():
                CLI.info("Mengklik 'Stay signed in' (KMSI)...")
                kmsi_btn.first.click()
                time.sleep(2.5)

            # Let's protect your account bypass
            if "proofs" in page.url or page.locator('#frmAddProof').count() > 0:
                CLI.info("Halaman 'Protect your account' terdeteksi. Melewati langsung ke Mailbox...")
                try:
                    page.evaluate("""() => {
                        const f = document.getElementById('frmAddProof') || document.querySelector('form');
                        if (f) {
                            let i = document.getElementById('iAction');
                            if (!i) {
                                i = document.createElement('input');
                                i.type = 'hidden';
                                i.name = 'action';
                                i.id = 'iAction';
                                f.appendChild(i);
                            }
                            i.value = 'Skip';
                            f.submit();
                        }
                    }""")
                except Exception:
                    pass
                time.sleep(2)
                page.goto("https://outlook.live.com/mail/0/", timeout=30000)
                time.sleep(3)

            if "outlook.live.com/mail" in page.url or "account.microsoft.com" in page.url:
                break
            time.sleep(1.5)

        # Pastikan masuk mailbox untuk sinkronisasi cookie penuh
        page.goto("https://outlook.live.com/mail/0/", timeout=30000)
        time.sleep(3.5)

        # 4. Ambil Cookies
        cookies = context.cookies()
        CLI.success(f"Berhasil login! Mengambil {len(cookies)} cookies sesi.")

        # 5. Simpan ke account.txt & sessions/<email>.json
        AccountStorage.save_account(
            email=email,
            password=password,
            outlook_status="ACTIVE",
            gpt_status="N/A",
            gpt_2fa_secret="",
            cookies=cookies
        )

        logger.complete({
            "Outlook Status": "ACTIVE",
            "Cookies Count": len(cookies)
        })

        CLI.print_account_summary(
            email=email,
            password=password,
            outlook_status="ACTIVE",
            gpt_status="N/A",
            secret_2fa=""
        )

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        email_arg = sys.argv[1].strip()
        pwd_arg = sys.argv[2].strip()
        login_and_save_session(email_arg, pwd_arg)
    else:
        print("\n=== LOGIN & SIMPAN COOKIE OUTLOOK ===")
        e = input("Masukkan Email: ").strip()
        p = input("Masukkan Password: ").strip()
        if e and p:
            login_and_save_session(e, p)
        else:
            print("Email dan Password tidak boleh kosong.")
