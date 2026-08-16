import sys
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

class CLI:
    @staticmethod
    def print_banner(proxy_status: bool, gpt_status: bool, outlook_headless: bool = False, gpt_headless: bool = False, account_count: int = 1, window_task: int = 1):
        proxy_tag = "[green]AKTIF[/green]" if proxy_status else "[yellow]NONAKTIF[/yellow]"
        gpt_tag = "[bold cyan]AKTIF (Full 2FA)[/bold cyan]" if gpt_status else "[dim]NONAKTIF[/dim]"
        outlook_hl_tag = "[magenta]HEADLESS (No GUI)[/magenta]" if outlook_headless else "[blue]GUI (Window)[/blue]"
        gpt_hl_tag = "[magenta]HEADLESS (No GUI)[/magenta]" if gpt_headless else "[blue]GUI (Window)[/blue]"
        
        banner_content = (
            f"[bold white]OUTLOOK + CHATGPT AUTOMATION CREATOR (config.json)[/bold white]\n"
            f"[dim]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/dim]\n"
            f"🎯 [bold]Target Akun[/bold]        : [bold green]{account_count} Akun[/bold green]\n"
            f"🪟 [bold]Window Task[/bold]        : [bold cyan]{window_task} Browser Parallel[/bold cyan]\n"
            f"🌐 [bold]Proxy Mode[/bold]         : {proxy_tag}\n"
            f"🤖 [bold]ChatGPT Auto-Reg[/bold]   : {gpt_tag}\n"
            f"📧 [bold]Outlook Browser[/bold]    : {outlook_hl_tag}\n"
            f"🧠 [bold]ChatGPT Browser[/bold]    : {gpt_hl_tag}\n"
            f"🕒 [bold]Timestamp[/bold]          : [dim]{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/dim]"
        )
        console.print(Panel(banner_content, title="🚀 [bold magenta]SYSTEM INITIALIZED[/bold magenta]", border_style="magenta", expand=False))

    @staticmethod
    def print_target_profile(email: str, password: str, first_name: str, last_name: str, dob_str: str):
        table = Table(title="📋 TARGET PROFIL PENDAFTARAN", border_style="cyan", show_header=True, header_style="bold cyan")
        table.add_column("Field", style="bold white", width=20)
        table.add_column("Data Yang Akan Digunakan", style="bold yellow")

        table.add_row("📧 Email", email)
        table.add_row("🔑 Password", password)
        table.add_row("👤 Nama Lengkap", f"{first_name} {last_name}")
        table.add_row("🎂 Tanggal Lahir", dob_str)

        console.print(Panel(table, border_style="cyan", expand=False))

    @staticmethod
    def step(step_num: int, total_steps: int, title: str, details: str = ""):
        txt = f"[bold cyan][{step_num}/{total_steps}][/bold cyan] [bold white]{title}[/bold white]"
        if details:
            txt += f"\n  [dim]↳ {details}[/dim]"
        console.print(txt)

    @staticmethod
    def success(msg: str):
        console.print(f"  [bold green]✓[/bold green] {msg}")

    @staticmethod
    def info(msg: str):
        console.print(f"  [bold blue]ℹ[/bold blue] {msg}")

    @staticmethod
    def warning(msg: str):
        console.print(f"  [bold yellow]⚠[/bold yellow] {msg}")

    @staticmethod
    def error(msg: str):
        console.print(f"  [bold red]✗[/bold red] {msg}")

    @staticmethod
    def print_account_summary(email: str, password: str, outlook_status: str, gpt_status: str, secret_2fa: str):
        table = Table(title="🎉 AKUN BERHASIL DIPROSES", border_style="green", show_header=True, header_style="bold green")
        table.add_column("Parameter", style="bold white", width=30)
        table.add_column("Nilai / Status", style="cyan")

        table.add_row("📧 Email Hotmail", email)
        table.add_row("🔑 Password", password)
        table.add_row("📬 Outlook Mailbox", f"[green]{outlook_status}[/green]")
        table.add_row("🤖 ChatGPT Account", f"[green]{gpt_status}[/green]" if gpt_status == "ACTIVE" else f"[dim]{gpt_status}[/dim]")
        table.add_row("🔐 ChatGPT 2FA Secret", f"[bold yellow]{secret_2fa}[/bold yellow]" if secret_2fa else "[dim]N/A[/dim]")
        table.add_row("📁 Disimpan Ke", "account.txt & logs/")

        console.print(Panel(table, border_style="green", expand=False))
