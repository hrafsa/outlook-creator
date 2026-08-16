import os
from datetime import datetime

class AccountLogger:
    def __init__(self, email: str, log_dir: str = "logs"):
        self.email = email
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        # Nama file log bersih
        safe_name = email.replace("@", "_at_").replace(".", "_")
        self.file_path = os.path.join(self.log_dir, f"{safe_name}.log")
        
        # Header log awal
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(f"=== LOG AKTIVITAS AKUN: {self.email} ===\n")
            f.write(f"Waktu Mulai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n")

    def log(self, step: str, message: str, status: str = "INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] [{status}] [{step}] {message}\n"
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(log_line)

    def complete(self, details: dict):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write("-" * 50 + "\n")
            f.write(f"[{timestamp}] [SUMMARY] Proses Selesai:\n")
            for k, v in details.items():
                f.write(f"  - {k}: {v}\n")
            f.write("=" * 50 + "\n\n")
