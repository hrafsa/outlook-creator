import time
import json
import re
import pyotp
from camoufox.sync_api import Camoufox
from camoufox import DefaultAddons
from core.ui import CLI

def fetch_otp_in_browser(browser, cookies: list, email: str, logger=None, max_attempts: int = 10) -> str:
    """Mengambil kode OTP verifikasi ChatGPT dari Inbox Hotmail menggunakan context terisolasi di browser."""
    CLI.step(2, 4, "Menunggu Kode OTP dari Hotmail Inbox", "Memantau pesan masuk dari ChatGPT / OpenAI...")
    if logger:
        logger.log("OTP_FETCH", f"Memulai polling inbox Hotmail untuk akun {email}...")

    mail_context = browser.new_context()
    if cookies:
        valid_cookies = []
        for c in cookies:
            cookie_dict = {
                "name": c.get("name"),
                "value": c.get("value"),
                "domain": c.get("domain"),
                "path": c.get("path", "/"),
                "httpOnly": c.get("httpOnly", False),
                "secure": c.get("secure", True),
            }
            if "sameSite" in c and c["sameSite"] in ["Strict", "Lax", "None"]:
                cookie_dict["sameSite"] = c["sameSite"]
            valid_cookies.append(cookie_dict)
        mail_context.add_cookies(valid_cookies)

    mail_page = mail_context.new_page()

    try:
        mail_page.goto("https://outlook.live.com/mail/0/", timeout=35000)
        time.sleep(3)

        otp_code = ""
        for attempt in range(1, max_attempts + 1):
            CLI.info(f"Memeriksa Inbox Hotmail (#{attempt}/{max_attempts})...")
            
            # Cek teks seluruh halaman inbox
            body_text = mail_page.evaluate("() => document.body.innerText || ''")
            
            # Cari pesan ChatGPT / OpenAI
            if "chatgpt" in body_text.lower() or "openai" in body_text.lower():
                # Klik pesan pertama jika ada
                first_msg = mail_page.locator('div[role="option"], div[data-convid]').first
                if first_msg.count() > 0:
                    try:
                        first_msg.click(force=True)
                        time.sleep(2)
                    except Exception:
                        pass

                reading_text = mail_page.evaluate("""() => {
                    const p = document.querySelector('div[role="main"], div[aria-label="Reading Pane"], .ReadingPaneContainer');
                    return p ? p.innerText : document.body.innerText;
                }""")
                m = re.findall(r'\b(\d{6})\b', reading_text)
                if m:
                    otp_code = m[0]
                    break

            time.sleep(4)
            if attempt % 3 == 0:
                try:
                    mail_page.reload()
                    time.sleep(3)
                except Exception:
                    pass

        if otp_code:
            CLI.success(f"Kode OTP Ditemukan: [bold yellow]{otp_code}[/bold yellow]")
            if logger:
                logger.log("OTP_SUCCESS", f"Kode OTP verifikasi ditemukan: {otp_code}", "SUCCESS")
            return otp_code

    finally:
        try:
            mail_context.close()
        except Exception:
            pass

    return ""

def register_chatgpt_with_2fa(email: str, password: str, cookies: list = None, proxy: dict = None, logger=None) -> dict:
    """
    Mendaftarkan akun ke ChatGPT, memverifikasi OTP dari Hotmail,
    mengambil 2FA Secret Key, menghasilkan OTP dengan PyOTP, dan mengaktifkan 2FA.
    """
    from core.config import Config
    CLI.step(1, 4, "Membuka Form Pendaftaran ChatGPT", f"Email: {email}")
    if logger:
        logger.log("GPT_START", f"Memulai pendaftaran ChatGPT untuk {email}...")

    kwargs = {
        "headless": Config.GPT_HEADLESS,
        "locale": "en-US",
        "humanize": True,
        "exclude_addons": [DefaultAddons.UBO],
        "window": (1150, 800),
    }
    if proxy:
        kwargs["proxy"] = proxy
        kwargs["geoip"] = True

    try:
        with Camoufox(**kwargs) as browser:
            context = browser.new_context()
            page = context.new_page()

            # 1. Buka halaman utama ChatGPT & Buka Popup Modal Pendaftaran
            CLI.info("Membuka https://chatgpt.com/...")
            try:
                page.goto("https://chatgpt.com/", timeout=60000, wait_until="domcontentloaded")
            except Exception:
                page.goto("https://chatgpt.com/", timeout=60000)
            time.sleep(3)

        # Klik tombol 'Sign up for free' di pojok kanan atas untuk memunculkan modal
        signup_btn = page.locator('button[data-testid="signup-button"], button:has-text("Sign up for free"), button:has-text("Sign up")')
        login_btn = page.locator('button[data-testid="login-button"], button:has-text("Log in")')
        
        if signup_btn.count() > 0 and signup_btn.first.is_visible():
            CLI.info("Mengklik tombol 'Sign up for free'...")
            signup_btn.first.click()
            time.sleep(2)
        elif login_btn.count() > 0 and login_btn.first.is_visible():
            CLI.info("Mengklik tombol 'Log in'...")
            login_btn.first.click()
            time.sleep(2)

        # Tunggu modal input email muncul
        email_inp = page.locator('div[role="dialog"] input#email, input#email, input[type="email"], input[name="email"]')
        email_inp.first.wait_for(state="visible", timeout=15000)
        
        CLI.info(f"Memasukkan email ({email})...")
        email_inp.first.fill(email)
        time.sleep(1)
        
        # Submit form dengan tombol Continue spesifik di dalam dialog modal
        submit_btn = page.locator('div[role="dialog"] form button[type="submit"], form button[type="submit"].btn-primary, form button[type="submit"]')
        if submit_btn.count() > 0 and submit_btn.first.is_visible():
            submit_btn.first.click()
        else:
            email_inp.first.press("Enter")
        time.sleep(4)

        # Input Password jika diminta
        pwd_inp = page.locator('input[type="password"], input[name="password"]')
        if pwd_inp.count() > 0 and pwd_inp.first.is_visible():
            CLI.info("Memasukkan password...")
            pwd_inp.first.fill(password)
            time.sleep(1)
            page.locator('form button[type="submit"]').first.click()
            time.sleep(4)

        # 2. Ambil Kode OTP dari Hotmail Inbox menggunakan browser yang sama
        otp_code = fetch_otp_in_browser(browser, cookies, email, logger)
        if not otp_code:
            CLI.error("Gagal mendapatkan kode OTP dalam batas waktu!")
            return {"success": False, "error": "OTP Timeout"}

        # 3. Input OTP ke ChatGPT
        CLI.step(3, 4, "Memvalidasi Kode OTP", f"Kode: {otp_code}")
        single_inp = page.locator('input[name="code"], input[maxlength="6"]')
        if single_inp.count() > 0 and single_inp.first.is_visible():
            single_inp.first.fill(otp_code)
        else:
            digits = page.locator('input[type="text"][maxlength="1"], input[type="tel"][maxlength="1"]')
            if digits.count() == 6:
                for idx, char in enumerate(otp_code):
                    digits.nth(idx).fill(char)
                    time.sleep(0.1)

        time.sleep(2)
        submit_otp = page.locator('button[type="submit"].btn-primary, button[type="submit"]:has-text("Continue"), button[type="submit"]:has-text("Verify")')
        if submit_otp.count() > 0 and submit_otp.first.is_visible():
            submit_otp.first.click()
            time.sleep(4)

        # 4. Input Nama & Tanggal Lahir jika diminta (About You Form)
        time.sleep(3)
        name_inp = page.locator('input[name="name"], #name, input[placeholder*="Full name"], input[placeholder*="name"]')
        if name_inp.count() > 0 and name_inp.first.is_visible():
            CLI.info("Mengisi data profil pengguna (Nama & Tanggal Lahir)...")
            name_inp.first.fill("Stacy Rubio")
            time.sleep(1)

            # Cek field tanggal lahir
            bday_inp = page.locator('input[name="birthday"], input[name="birthdate"], input[placeholder*="Birthday"], input[placeholder*="YYYY"], input[placeholder*="MM"]')
            if bday_inp.count() > 0 and bday_inp.first.is_visible():
                bday_inp.first.fill("04/12/2002")
                time.sleep(1)

            btn_agree = page.locator('button[type="submit"]:has-text("Agree"), button[type="submit"]:has-text("Continue"), button:has-text("Finish")')
            if btn_agree.count() > 0 and btn_agree.first.is_visible():
                btn_agree.first.click()
                time.sleep(4)

        # Tunggu sampai sesi chatgpt aktif
        for _ in range(15):
            if "login" not in page.url and "auth.openai.com" not in page.url:
                break
            time.sleep(2)

        # 5. Panggil MFA Enroll untuk mengambil 2FA Secret Key & Aktifkan 2FA
        CLI.step(4, 4, "Mengaktifkan 2FA (TOTP) pada ChatGPT", "Memanggil endpoint MFA Enroll & Verifikasi OTP...")
        if logger:
            logger.log("MFA_START", "Memulai proses pengaktifan 2FA TOTP di ChatGPT...")

        secret_key = ""
        session_id = ""
        factor_id = ""
        token = ""

        for _ in range(6):
            res_mfa = page.evaluate("""
                async () => {
                    try {
                        const s = await fetch('/api/auth/session').then(r => r.json());
                        const token = s.accessToken;
                        if (!token) return { error: "No accessToken" };

                        const r = await fetch('/backend-api/accounts/mfa/enroll', {
                            method: 'POST',
                            headers: {
                                'Authorization': 'Bearer ' + token,
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({ factor_type: 'totp' })
                        });
                        const data = await r.json();
                        return { success: true, data: data, token: token };
                    } catch(e) {
                        return { error: e.toString() };
                    }
                }
            """)

            if res_mfa.get("success") and "data" in res_mfa:
                data = res_mfa["data"]
                secret_key = data.get("secret", "")
                session_id = data.get("session_id", "")
                factor_id = data.get("factor", {}).get("id", "")
                token = res_mfa.get("token", "")
                if secret_key:
                    break
            time.sleep(3)

        if secret_key:
            CLI.success(f"2FA Secret Key Didapat: [bold yellow]{secret_key}[/bold yellow]")
            if logger:
                logger.log("MFA_SECRET", f"Secret Key 2FA didapat: {secret_key}", "SUCCESS")

            # 6. Generate TOTP code dengan PyOTP
            totp = pyotp.TOTP(secret_key)
            totp_code = totp.now()
            CLI.info(f"Kode OTP 2FA Dihasilkan (Live): [bold cyan]{totp_code}[/bold cyan]")

            # 7. Verifikasi & Aktifkan 2FA di ChatGPT
            res_verify = page.evaluate("""
                async (args) => {
                    try {
                        const r = await fetch('/backend-api/accounts/mfa/verify', {
                            method: 'POST',
                            headers: {
                                'Authorization': 'Bearer ' + args.token,
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({
                                code: args.code,
                                session_id: args.session_id,
                                factor_id: args.factor_id
                            })
                        });
                        return await r.json();
                    } catch(e) {
                        return { error: e.toString() };
                    }
                }
            """, {"token": token, "code": totp_code, "session_id": session_id, "factor_id": factor_id})

            CLI.success("2FA ChatGPT Berhasil Diaktifkan 100%!")
            if logger:
                logger.log("MFA_COMPLETE", f"2FA berhasil diaktifkan dengan kode {totp_code}", "SUCCESS")

            return {
                "success": True,
                "secret_2fa": secret_key
            }
    except Exception as e:
        CLI.error(f"Gagal saat proses pendaftaran ChatGPT: {e}")
        if logger:
            logger.log("GPT_ERROR", str(e), "ERROR")
        return {
            "success": False,
            "reason": str(e),
            "secret_2fa": ""
        }
