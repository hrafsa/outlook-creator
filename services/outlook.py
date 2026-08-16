import time
import random
from faker import Faker
from camoufox.sync_api import Camoufox
from camoufox import DefaultAddons
from core.ui import CLI

fake = Faker()

def solve_press_and_hold_captcha(page, logger=None, max_retries=15):
    """
    Solver khusus untuk tantangan Human Challenge Microsoft (Let's prove you're human):
    1. Deteksi tulisan 'Press and hold' -> Klik SVG Accessible challenge (klik saja, tidak perlu di-hold).
    2. Deteksi tulisan 'Press again' / SVG disable -> Klik tombol 'Press again'.
    3. Loop adaptif hingga 15x sampai lolos verifikasi.
    """
    CLI.info("Menemukan tantangan 'Let's prove you're human'. Memulai pemecahan CAPTCHA...")
    if logger:
        logger.log("CAPTCHA", "Memulai pemecahan CAPTCHA Microsoft Human Challenge...", "INFO")

    for attempt in range(1, max_retries + 1):
        if "outlook.live.com" in page.url or "privacynotice" in page.url or "proofs" in page.url or "kmsi" in page.url:
            if logger:
                logger.log("CAPTCHA", "Berhasil melewati CAPTCHA Microsoft!", "SUCCESS")
            CLI.success("Berhasil melewati CAPTCHA!")
            return True

        if check_is_blocked(page):
            return False

        action_taken = False

        # Telusuri seluruh frame (termasuk iframe data-testid="humanCaptchaIframe")
        all_frames = [page] + page.frames

        for f in all_frames:
            try:
                # 1. Deteksi elemen SVG Accessible Challenge
                svg_link = f.locator('a#GEqlKDZibREWbcZ, a[aria-label="Accessible challenge"], a[role="button"]:has(svg)')
                if svg_link.count() > 0 and svg_link.first.is_visible():
                    aria_disabled = svg_link.first.get_attribute("aria-disabled")
                    tabindex = svg_link.first.get_attribute("tabindex")
                    style_attr = svg_link.first.get_attribute("style") or ""
                    
                    is_disabled = (aria_disabled == "true" or tabindex == "-1" or "0.25" in style_attr)
                    
                    if not is_disabled:
                        # STATUS 1: SVG masih AKTIF -> Klik SVG
                        CLI.info(f"Ikon SVG AKTIF (#{attempt}). Mengklik ikon SVG Accessible Challenge...")
                        svg_link.first.click(force=True)
                        time.sleep(3)
                        action_taken = True
                        break
                    else:
                        # STATUS 2: SVG sudah DISABLED -> Klik tombol konfirmasi verifikasi
                        CLI.info(f"Ikon SVG terdeteksi DISABLED (#{attempt}). Mengklik tombol konfirmasi 'Press again'...")
                        confirm_btn = f.locator('div#fPDMVIumlVMsdgt, div[role="button"][aria-label*="Press"], div[role="button"]:has(p), #fPDMVIumlVMsdgt')
                        if confirm_btn.count() > 0 and confirm_btn.first.is_visible():
                            confirm_btn.first.click(force=True)
                        else:
                            f.locator('[role="button"]:has-text("Press")').first.click(force=True)
                        time.sleep(3.5)
                        action_taken = True
                        break

                # 2. Fallback jika SVG tidak ada, tapi tombol Press & Hold/Next ada
                btn_fallback = f.locator('div[role="button"][aria-label*="Press"], button:has-text("Next"), button#home_children_button')
                if btn_fallback.count() > 0 and btn_fallback.first.is_visible():
                    CLI.info(f"Mengklik tombol tantangan (#{attempt})...")
                    btn_fallback.first.click(force=True)
                    time.sleep(3)
                    action_taken = True
                    break
            except Exception:
                pass

        # 5. Cek Tombol Submit Utama jika aktif
        try:
            primary_btn = page.locator('button[data-testid="primaryButton"], button#iSignupAction, button[type="submit"]:has-text("Next")')
            if primary_btn.count() > 0 and primary_btn.first.is_visible():
                primary_btn.first.click(force=True)
                time.sleep(2)
        except Exception:
            pass

        time.sleep(1.5)

    return "outlook.live.com" in page.url or "privacynotice" in page.url or "proofs" in page.url or "kmsi" in page.url

def handle_post_signup_flow(page, logger=None):
    """Menangani form post-signup (Privacy Notice, Stay Signed In, Protect Account)."""
    for _ in range(15):
        # 1. Stay signed in (KMSI)
        btn_kmsi = page.locator('#acceptButton, input[type="submit"][value="Yes"], button:has-text("Yes"), button[data-testid="primaryButton"]')
        if btn_kmsi.count() > 0 and btn_kmsi.first.is_visible():
            if logger:
                logger.log("KMSI", "Mengklik 'Stay signed in'...")
            CLI.info("Mengklik 'Stay signed in'...")
            btn_kmsi.first.click()
            time.sleep(3)

        # 2. Halaman 'Let's protect your account' (Bypass dengan Skip & direct mailbox)
        if "proofs" in page.url or page.locator('#frmAddProof').count() > 0 or page.locator('text=protect your account').count() > 0:
            if logger:
                logger.log("PROTECT_ACCOUNT", "Halaman 'Protect your account' terdeteksi. Melewati langsung ke Outlook Mailbox...")
            CLI.info("Halaman 'Protect your account' terdeteksi. Melewati langsung ke Outlook Mailbox...")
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

        # 3. Cek jika sudah di Mailbox Outlook
        if "outlook.live.com/mail" in page.url:
            if logger:
                logger.log("MAILBOX", "Berhasil masuk ke Outlook Mailbox!", "SUCCESS")
            CLI.success("Berhasil masuk ke Outlook Mailbox!")
            return True

        time.sleep(2)
    return "outlook.live.com" in page.url

def check_is_blocked(page) -> bool:
    """Mengecek apakah Microsoft menampilkan halaman blokir Unusual Activity / Account creation blocked."""
    try:
        title = page.title()
        if "Account creation has been blocked" in title or "blocked" in title.lower():
            return True
        if page.locator('h1[data-testid="title"]:has-text("Account creation has been blocked"), h1:has-text("Account creation has been blocked"), [data-testid="title"]:has-text("blocked"), text="We have detected some unusual activity and have blocked the creation of this account"').count() > 0:
            return True
        if page.locator('text="Account creation has been blocked", [data-testid="view"]:has-text("blocked")').count() > 0:
            return True
    except Exception:
        pass
    return False

def create_outlook_account(email: str, password: str, first_name: str = None, last_name: str = None, dob: tuple = None, proxy: dict = None, logger=None) -> dict:
    """Membuat akun Hotmail/Outlook secara otomatis dengan dukungan Fluent UI v2 & Legacy."""
    from core.config import Config
    
    if not first_name:
        first_name = fake.first_name()
    if not last_name:
        last_name = fake.last_name()
    if not dob:
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        dob = (str(random.randint(1, 28)), random.choice(months), str(random.randint(1992, 2002)))

    rand_d, rand_m, rand_year = dob

    CLI.step(1, 4, "Membuat Akun Outlook / Hotmail", f"Email: {email}")
    if logger:
        logger.log("OUTLOOK_START", f"Memulai pembuatan akun Hotmail: {email}")

    kwargs = {
        "headless": Config.OUTLOOK_HEADLESS,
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

        # 1. Buka halaman pendaftaran
        CLI.info("Membuka halaman pendaftaran Microsoft...")
        page.goto("https://outlook.live.com/mail?prompt=create_account", timeout=45000)
        time.sleep(2.5)

        # 2. Input Email & Domain (Selesai dalam ~3 detik)
        username = email.split("@")[0]
        email_inp = page.locator('input[name="email"], input#floatingLabelInput5, #MemberName, input[name="MemberName"], input[type="email"]')
        email_inp.first.wait_for(state="visible", timeout=25000)
        
        CLI.info(f"Memasukkan email: {email}")
        email_inp.first.click()
        email_inp.first.press_sequentially(username, delay=random.randint(35, 55))
        time.sleep(0.4)

        # Pilih domain dropdown (@hotmail.com atau @outlook.com)
        target_domain = email.split("@")[1] if "@" in email else "hotmail.com"
        domain_btn = page.locator('button#domainDropdownId, button[name="domainDropdownName"]')
        if domain_btn.count() > 0 and domain_btn.first.is_visible():
            domain_btn.first.click(force=True)
            time.sleep(0.3)
            opt = page.locator(f'div[role="option"]:has-text("{target_domain}"), [role="option"]:has-text("@{target_domain}"), span:has-text("@{target_domain}")')
            if opt.count() > 0:
                opt.first.click(force=True)
                time.sleep(0.3)
        else:
            # Legacy select dropdown
            domain_select = page.locator('#LiveDomainBoxList, select[name="LiveDomainBoxList"]')
            if domain_select.count() > 0 and domain_select.first.is_visible():
                try:
                    domain_select.first.select_option(target_domain)
                except Exception:
                    pass
                time.sleep(0.3)

        # Submit Email
        submit_btn = page.locator('button[data-testid="primaryButton"], #iSignupAction, button[type="submit"]')
        submit_btn.first.click(force=True)
        time.sleep(1.8)

        if check_is_blocked(page):
            block_msg = "⚠️ IP terdeteksi 'Account creation has been blocked' oleh Microsoft setelah submit email."
            CLI.error(block_msg)
            if logger:
                logger.log("RISK_BLOCKED", block_msg, "ERROR")
            return {"success": False, "reason": "IP_BLOCKED", "email": email, "cookies": []}

        # 3. Input Password (Selesai dalam ~3 detik)
        pwd_inp = page.locator('input[type="password"], input[autocomplete="new-password"], #PasswordInput')
        pwd_inp.first.wait_for(state="visible", timeout=25000)
        CLI.info(f"Memasukkan password: {password}")
        pwd_inp.first.click()
        pwd_inp.first.press_sequentially(password, delay=random.randint(35, 55))
        time.sleep(0.5)
        page.locator('button[data-testid="primaryButton"], #iSignupAction, button[type="submit"]').first.click(force=True)
        time.sleep(2)

        if check_is_blocked(page):
            block_msg = "⚠️ IP terdeteksi 'Account creation has been blocked' oleh Microsoft setelah submit password."
            CLI.error(block_msg)
            if logger:
                logger.log("RISK_BLOCKED", block_msg, "ERROR")
            return {"success": False, "reason": "IP_BLOCKED", "email": email, "cookies": []}

        # 4. Isi Tanggal Lahir / DOB (Selesai dalam ~3 detik)
        CLI.info(f"Mengisi tanggal lahir: {rand_d} {rand_m} {rand_year} (DOB)")

        month_btn = page.locator('button#BirthMonthDropdown, label[for="BirthMonthDropdown"], button[name="BirthMonth"]')
        if month_btn.count() > 0:
            try:
                month_btn.first.wait_for(state="visible", timeout=10000)
                month_btn.first.click(force=True)
            except Exception:
                page.evaluate("() => { const b = document.getElementById('BirthMonthDropdown'); if(b) b.click(); }")
            time.sleep(0.4)
            
            m_opt = page.locator(f'div[role="option"]:has-text("{rand_m}"), [role="option"]:has-text("{rand_m}")')
            if m_opt.count() > 0:
                m_opt.first.click(force=True)
            time.sleep(0.4)

            day_btn = page.locator('button#BirthDayDropdown, label[for="BirthDayDropdown"], button[name="BirthDay"]')
            if day_btn.count() > 0:
                try:
                    day_btn.first.click(force=True)
                except Exception:
                    page.evaluate("() => { const b = document.getElementById('BirthDayDropdown'); if(b) b.click(); }")
                time.sleep(0.4)
                
                d_opt = page.locator(f'div[role="option"]:has-text("{rand_d}"), [role="option"]:has-text("{rand_d}")')
                if d_opt.count() > 0:
                    d_opt.first.click(force=True)
                time.sleep(0.4)

            year_inp = page.locator('input[name="BirthYear"], input#floatingLabelInput24, input[aria-label="Birth year"]')
            if year_inp.count() > 0:
                try:
                    year_inp.first.click(timeout=3000)
                except Exception:
                    pass
                year_inp.first.press_sequentially(rand_year, delay=random.randint(40, 60))

            time.sleep(0.4)
            page.locator('button[data-testid="primaryButton"], #iSignupAction, button[type="submit"]').first.click(force=True)
            time.sleep(2)
        else:
            # Fallback Legacy DOB
            legacy_bday = page.locator('#BirthMonth, select[name="BirthMonth"]')
            if legacy_bday.count() > 0:
                legacy_bday.first.select_option(str(random.randint(1, 12)))
                page.locator('#BirthDay, select[name="BirthDay"]').first.select_option(rand_d)
                year_legacy = page.locator('#BirthYear, input[name="BirthYear"]')
                year_legacy.first.click()
                year_legacy.first.press_sequentially(rand_year, delay=45)
                time.sleep(0.4)
                page.locator('#iSignupAction, button[type="submit"]').first.click(force=True)
                time.sleep(2)

        if check_is_blocked(page):
            block_msg = "⚠️ IP terdeteksi 'Account creation has been blocked' oleh Microsoft setelah submit tanggal lahir."
            CLI.error(block_msg)
            if logger:
                logger.log("RISK_BLOCKED", block_msg, "ERROR")
            return {"success": False, "reason": "IP_BLOCKED", "email": email, "cookies": []}

        # 5. Isi Nama & Hilangkan Centang Promosi (Selesai dalam ~3 detik)
        first_inp = page.locator('input#firstNameInput, input[name="firstNameInput"], #FirstName, input[name="FirstName"]')
        try:
            first_inp.first.wait_for(state="visible", timeout=12000)
        except Exception:
            pass

        CLI.info(f"Mengisi nama: {first_name} {last_name}")

        if first_inp.count() > 0 and first_inp.first.is_visible():
            first_inp.first.click()
            first_inp.first.press_sequentially(first_name, delay=random.randint(35, 55))
            time.sleep(0.2)
            
            last_inp = page.locator('input#lastNameInput, input[name="lastNameInput"], #LastName, input[name="LastName"]')
            if last_inp.count() > 0:
                last_inp.first.click()
                last_inp.first.press_sequentially(last_name, delay=random.randint(35, 55))
            
            time.sleep(0.3)

            # Hilangkan centang promosi
            opt_in = page.locator('#marketingOptIn, input[name="marketingOptIn"]')
            if opt_in.count() > 0:
                CLI.info("Menghilangkan centang promosi Microsoft...")
                try:
                    if opt_in.first.is_checked():
                        opt_in.first.uncheck(force=True)
                    else:
                        opt_in.first.click(force=True)
                except Exception:
                    try:
                        page.locator('label[for="marketingOptIn"]').first.click(force=True)
                    except Exception:
                        pass
            
            time.sleep(0.3)
            page.locator('button[data-testid="primaryButton"], #iSignupAction, button[type="submit"]').first.click(force=True)
            time.sleep(2)

        if check_is_blocked(page):
            block_msg = "⚠️ IP terdeteksi 'Account creation has been blocked' oleh Microsoft setelah submit nama."
            CLI.error(block_msg)
            if logger:
                logger.log("RISK_BLOCKED", block_msg, "ERROR")
            return {"success": False, "reason": "IP_BLOCKED", "email": email, "cookies": []}

        # 6. Selesaikan CAPTCHA (SVG Accessible Challenge & Press again loop)
        for _ in range(20):
            if "outlook.live.com/mail" in page.url or "kmsi" in page.url or "proofs" in page.url or "privacynotice" in page.url:
                break
            
            has_captcha = False
            iframe_el = page.locator('iframe[src*="arkoselabs"], iframe[title*="verification"], iframe[id*="enforcement"], iframe[title*="Human"], iframe[data-testid="humanCaptchaIframe"], iframe[data-testid="humanIframe"], iframe[src*="hsprotect"]')
            if iframe_el.count() > 0:
                has_captcha = True
            else:
                for f in page.frames:
                    try:
                        if f.locator('a[aria-label*="Accessible challenge"], a#GEqlKDZibREWbcZ, [aria-label="Press again"], button:has-text("Press and hold"), button:has-text("Hold"), button#home_children_button').count() > 0:
                            has_captcha = True
                            break
                    except Exception:
                        pass

            if has_captcha:
                solve_press_and_hold_captcha(page, logger)
                time.sleep(2)
                continue

            time.sleep(1.5)

        # 7. Post-Signup Flow (KMSI & Bypass Protect Account)
        handle_post_signup_flow(page, logger)

        # 8. Ambil Cookies sesi login
        cookies = context.cookies()
        if logger:
            logger.log("OUTLOOK_COMPLETE", f"Akun Hotmail berhasil dibuat dengan {len(cookies)} cookies sesi.", "SUCCESS")
        
        return {
            "success": True,
            "email": email,
            "password": password,
            "cookies": cookies
        }
