# Camoufox Outlook + ChatGPT Automation Creator & 2FA Activator

Sistem otomatisasi terpadu untuk membuat akun **Microsoft Outlook / Hotmail**, mendaftarkannya secara langsung ke **ChatGPT**, menangkap kode OTP dari kotak masuk Hotmail, dan mengaktifkan **2-Factor Authentication (2FA / TOTP)** secara otomatis.

---

## 🏗️ Arsitektur Proyek

```text
outlook-creator/
├── config.json              # Konfigurasi utama (Proxy, Fitur GPT, Domain, Prefix, Headless)
├── example.config.json      # Template contoh konfigurasi
├── main.py                  # Entry point utama (Pembuatan akun baru + staging)
├── register_gpt.py          # Script pemroses antrean akun di temporary_account.txt
├── login_outlook.py         # Script login akun lama & penangkap cookies sesi
├── requirements.txt         # Dependensi Python resmi
├── .gitignore               # Proteksi file kredensial & environment
├── account.txt              # Penyimpanan akun resmi (Outlook + ChatGPT Aktif 2FA)
├── temporary_account.txt    # Penampung sementara akun Outlook siap registrasi GPT
├── proxy.txt                # Daftar proxy khusus pembuatan Outlook (host:port:user:pass)
├── core/
│   ├── config.py            # Loader config.json & generator kredensial
│   ├── ui.py                # Rich CLI UI (Banner, table profil, summary)
│   ├── logger.py            # Logger per-akun (Disimpan ke logs/<email>.log)
│   └── storage.py           # Manajemen penyimpanan account.txt, temp, & sessions
├── services/
│   ├── outlook.py           # Engine pendaftaran Microsoft Hotmail (Fluent v2)
│   ├── chatgpt.py           # Engine pendaftaran ChatGPT & aktivasi 2FA TOTP
│   └── px_native.py         # Pure Python PerimeterX cipher stack
├── logs/                    # Folder log aktivitas terpisah untuk tiap akun
└── sessions/                # Folder session cookies JSON terpisah untuk tiap akun
```

---

## 🚀 Panduan Instalasi & Setup

Ikuti langkah-langkah berikut untuk menyiapkan lingkungan proyek dari awal:

### 1. Buat dan Aktifkan Virtual Environment (Venv)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependensi Python
```powershell
pip install -r requirements.txt
```

### 3. Unduh Browser Camoufox
```powershell
camoufox fetch
```

### 4. Salin dan Sesuaikan File Konfigurasi
Salin template konfigurasi bawaan ke `config.json`:
```powershell
copy example.config.json config.json
```

### 5. Setup Proxy (Opsional)
Jika mengaktifkan `"PROXY": true` di `config.json`, masukkan daftar proxy ke dalam `proxy.txt` dengan format:
```text
host:port:username:password
```

---

## ⚙️ Konfigurasi (`config.json` & `example.config.json`)

```json
{
  "PROXY": true,
  "GPT_REGISTER": true,
  "GPT_HEADLESS": true,
  "OUTLOOK_HEADLESS": false,
  "EMAIL_DOMAIN": "hotmail.com",
  "EMAIL_PREFIX": "user_",
  "ACCOUNT_COUNT": 5,
  "WINDOW_TASK": 2
}
```

* `PROXY`: `true` untuk menggunakan rotasi proxy acak dari `proxy.txt` **hanya saat membuat akun Outlook**. Pendaftaran ChatGPT otomatis menggunakan koneksi direct yang cepat.
* `GPT_REGISTER`: `true` untuk otomatis mendaftarkan akun ke ChatGPT + aktivasi 2FA setelah Hotmail selesai dibuat.
* `GPT_HEADLESS`: `true` untuk menjalankan browser ChatGPT di background (tanpa jendela GUI).
* `OUTLOOK_HEADLESS`: `false` untuk menampilkan jendela browser Outlook saat proses registrasi.
* `EMAIL_DOMAIN`: `"hotmail.com"` atau `"outlook.com"` (pilihan domain email pendaftaran).
* `EMAIL_PREFIX`: `"user_"` (awalan custom untuk username email yang dibuat).
* `ACCOUNT_COUNT`: Jumlah total akun yang ingin dibuat (misalnya `5`, `10`, `50`).
* `WINDOW_TASK`: Jumlah jendela browser / worker paralel yang berjalan bersamaan (misalnya `2`, `3`, `5`).

---

## 🔄 Alur Step-by-Step Pendaftaran

### 1. Pendaftaran Microsoft Outlook / Hotmail (`services/outlook.py`)
1. **Layar 1 (Create Account)**:
   * Input email username ke `input[name="email"]`.
   * Klik dropdown `button#domainDropdownId` $\rightarrow$ pilih opsi `@hotmail.com` atau `@outlook.com` $\rightarrow$ Submit.
2. **Layar 2 (Create Password)**:
   * Isi password ke `input[type="password"]` $\rightarrow$ Submit.
3. **Layar 3 (Add Details / DOB - Tanggal Lahir)**:
   * Pilih dropdown Bulan (`#BirthMonthDropdown`), Tanggal (`#BirthDayDropdown`), dan ketik Tahun lahir (`input[name="BirthYear"]`) $\rightarrow$ Submit.
4. **Layar 4 (Add Name - Nama & Promosi)**:
   * Isi First Name (`#firstNameInput`) dan Last Name (`#lastNameInput`).
   * Hilangkan centang promosi Microsoft (`#marketingOptIn`) $\rightarrow$ Submit.
5. **Layar 5 (Tantangan CAPTCHA: "Let's prove you're human")**:
   * **Status 1 (SVG Aktif)**: Mendeteksi link Accessible Challenge SVG (`a#GEqlKDZibREWbcZ:not([aria-disabled="true"])`) $\rightarrow$ klik ikon SVG.
   * **Status 2 (SVG Disabled)**: Mendeteksi SVG ternonaktifkan (`aria-disabled="true"`, `tabindex="-1"`, `opacity: 0.25`) $\rightarrow$ klik tombol konfirmasi verifikasi (`div[role="button"][aria-label*="Press"]`).
   * Loop adaptif hingga 15x sampai lolos verifikasi dan redirect.
6. **Layar 6 (Post-Signup Flow & Staging)**:
   * Klik *Stay signed in* (KMSI) jika muncul $\rightarrow$ otomatis bypass *Let's protect your account* langsung ke mailbox Outlook.
   * Simpan session cookies dan **amankan akun ke `temporary_account.txt`**.

---

### 2. Pendaftaran & Verifikasi ChatGPT 2FA (`services/chatgpt.py`)
1. **Buka ChatGPT**:
   Navigasi ke `https://chatgpt.com/` secara langsung (Direct connection).
2. **Input Email & Form**:
   Buka modal *Sign up* $\rightarrow$ isi email $\rightarrow$ submit form $\rightarrow$ isi password.
3. **Penangkapan Kode OTP dari Hotmail**:
   Buka mailbox Hotmail menggunakan cookies sesi $\rightarrow$ tangkap kode 6-digit OpenAI.
4. **Validasi Profil & Aktivasi 2FA TOTP**:
   * Submit OTP dan isi profil jika diminta.
   * Daftarkan MFA TOTP via `POST /backend-api/accounts/mfa/enroll`.
   * Hasilkan kode verifikasi live via **PyOTP** dan validasi ke `POST /backend-api/accounts/mfa/verify`.
5. **Promosi Akun**:
   Pindahkan kredensial dari `temporary_account.txt` ke `account.txt` dengan status `ACTIVE` dan Secret Key 2FA lengkap.

---

## 📄 Format Penyimpanan Akun

### 1. `account.txt` (Akun Resmi yang Selesai Diproses)
```text
# FORMAT: EMAIL | PASSWORD | OUTLOOK_STATUS | CHATGPT_STATUS | CHATGPT_2FA_SECRET | CREATED_AT
user_example@hotmail.com | PasswordExample123! | ACTIVE | ACTIVE | JBSWY3DPEHPK3PXP | 2026-01-01 12:00:00
```

### 2. `temporary_account.txt` (Antrean Akun Outlook yang Menunggu Pendaftaran GPT)
```text
# TEMPORARY ACCOUNTS (OUTLOOK READY, PENDING CHATGPT REGISTRATION)
# FORMAT: EMAIL | PASSWORD | CREATED_AT
user_example@hotmail.com | PasswordExample123! | 2026-01-01 12:00:00
```

---

## 🎮 Perintah Eksekusi

### 1. Membuat Akun Lengkap Baru (Outlook + ChatGPT + 2FA)
```powershell
python main.py
```
*Jika pembuatan Outlook sukses namun pendaftaran ChatGPT terputus/gagal, akun otomatis tersimpan di `temporary_account.txt` sehingga tidak akan pernah hangus.*

### 2. Memproses Ulang Akun dari `temporary_account.txt`
```powershell
python register_gpt.py
```
*Membaca seluruh antrean di `temporary_account.txt`, mendaftarkannya ke ChatGPT + 2FA, dan memindahkannya ke `account.txt`.*

### 3. Login Akun Outlook Lama & Menyimpan Cookie Sesi
```powershell
python login_outlook.py email@hotmail.com password_kamu
```
