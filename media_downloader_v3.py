import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

APP_NAME = "Media Downloader"
APP_VERSION = "3.0"
BG = "#050505"
PANEL = "#101010"
PANEL_ALT = "#151515"
BORDER = "#343434"
WHITE = "#F4F4F2"
MUTED = "#A5A5A0"
ORANGE = "#FF5A1F"
AMBER = "#FFB52E"
LIME = "#B7D531"
RED = "#EF4444"
DEFAULT_FOLDER = str(Path.home() / "Downloads")


def app_resource_path(relative: str) -> str:
    """Resolve resources in source mode and in a PyInstaller one-file build."""
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return str(Path(base) / relative)


def find_ffmpeg() -> str | None:
    """Return the folder containing bundled or PATH-installed FFmpeg."""
    candidates = [
        Path(app_resource_path("ffmpeg.exe")),
        Path(app_resource_path("vendor/ffmpeg/bin/ffmpeg.exe")),
        Path(__file__).resolve().parent / "vendor" / "ffmpeg" / "bin" / "ffmpeg.exe",
    ]
    for exe in candidates:
        if exe.is_file():
            return str(exe.parent)
    located = shutil.which("ffmpeg")
    if located:
        return str(Path(located).resolve().parent)
    return None


def format_bytes(value) -> str:
    if value is None:
        return "—"
    value = float(value)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def format_duration(seconds) -> str:
    if seconds is None:
        return "—"
    seconds = max(0, int(seconds))
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    return f"{hours:02d}:{mins:02d}:{secs:02d}" if hours else f"{mins:02d}:{secs:02d}"


def is_supported_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        allowed = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be"}
        return parsed.scheme in ("http", "https") and host in allowed
    except Exception:
        return False


class MediaDownloaderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} {APP_VERSION}")
        self.root.geometry("940x760")
        self.root.minsize(820, 690)
        self.root.configure(bg=BG)

        self.events: queue.Queue = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.is_downloading = False
        self.last_output = None
        self.history_path = Path.home() / "AppData" / "Local" / "MediaDownloader" / "history.json"
        if os.name != "nt":
            self.history_path = Path.home() / ".local" / "share" / "media-downloader" / "history.json"

        self.url_var = tk.StringVar()
        self.folder_var = tk.StringVar(value=DEFAULT_FOLDER)
        self.format_var = tk.StringVar(value="MP4 compatível · H.264")
        self.quality_var = tk.StringVar(value="Melhor disponível")
        self.status_var = tk.StringVar(value="Aguardando um link do YouTube")
        self.progress_var = tk.DoubleVar(value=0)
        self.percent_var = tk.StringVar(value="0%")
        self.speed_var = tk.StringVar(value="—")
        self.eta_var = tk.StringVar(value="—")
        self.title_var = tk.StringVar(value="Nenhum arquivo em processamento")
        self.open_after_var = tk.BooleanVar(value=False)

        self._configure_styles()
        self._build_ui()
        self._refresh_ffmpeg_badge()
        self.root.after(100, self._process_events)

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Dark.TCombobox",
            fieldbackground="#191919", background="#222222",
            foreground=WHITE, arrowcolor=ORANGE, bordercolor=BORDER,
            lightcolor=BORDER, darkcolor=BORDER, padding=9,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", "#191919"), ("disabled", "#111111")],
            foreground=[("readonly", WHITE), ("disabled", "#777777")],
            selectbackground=[("readonly", "#191919")],
            selectforeground=[("readonly", WHITE)],
        )
        style.configure(
            "Orange.Horizontal.TProgressbar", troughcolor="#292929",
            background=ORANGE, bordercolor="#292929", lightcolor=ORANGE,
            darkcolor=ORANGE, thickness=12,
        )

    def _card(self, parent, padx=18, pady=16):
        outer = tk.Frame(parent, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        outer.pack(fill="x", pady=(0, 13))
        inner = tk.Frame(outer, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=padx, pady=pady)
        return inner

    def _section_label(self, parent, text, color=AMBER):
        tk.Label(parent, text=text.upper(), bg=PANEL, fg=color,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 9))

    def _build_ui(self):
        self._build_header()
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=28, pady=(17, 12))

        link_card = self._card(main, padx=20, pady=17)
        self._section_label(link_card, "01  /  Link do YouTube")
        link_row = tk.Frame(link_card, bg=PANEL)
        link_row.pack(fill="x")
        self.url_entry = tk.Entry(
            link_row, textvariable=self.url_var, bg="#191919", fg=WHITE,
            insertbackground=WHITE, relief="flat", font=("Segoe UI", 11),
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ORANGE,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=11)
        self._button(link_row, "COLAR", self.paste_link, secondary=True, width=9).pack(side="left", padx=(9, 0))
        self._button(link_row, "LIMPAR", self.clear_link, secondary=True, width=9).pack(side="left", padx=(7, 0))

        config_card = self._card(main, padx=20, pady=17)
        self._section_label(config_card, "02  /  Configuração de saída")
        grid = tk.Frame(config_card, bg=PANEL)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        left = tk.Frame(grid, bg=PANEL)
        left.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        right = tk.Frame(grid, bg=PANEL)
        right.grid(row=0, column=1, sticky="ew", padx=(12, 0))
        tk.Label(left, text="FORMATO", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 7))
        self.format_combo = ttk.Combobox(
            left, textvariable=self.format_var, state="readonly", style="Dark.TCombobox",
            values=["MP4 compatível · H.264", "MP4 · melhor qualidade", "MP3 · áudio 192 kbps"],
            font=("Segoe UI", 10),
        )
        self.format_combo.pack(fill="x")
        self.format_combo.bind("<<ComboboxSelected>>", self._format_changed)
        tk.Label(right, text="QUALIDADE MÁXIMA", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 7))
        self.quality_combo = ttk.Combobox(
            right, textvariable=self.quality_var, state="readonly", style="Dark.TCombobox",
            values=["Melhor disponível", "1080p", "720p", "480p", "360p"],
            font=("Segoe UI", 10),
        )
        self.quality_combo.pack(fill="x")
        tk.Label(
            config_card,
            text="H.264 prioriza reprodução no Windows. ‘Melhor qualidade’ pode usar AV1/VP9 dependendo da fonte.",
            bg=PANEL, fg="#858585", font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(10, 0))

        folder_card = self._card(main, padx=20, pady=17)
        folder_header = tk.Frame(folder_card, bg=PANEL)
        folder_header.pack(fill="x")
        self._section_label(folder_header, "03  /  Pasta de destino")
        folder_row = tk.Frame(folder_card, bg=PANEL)
        folder_row.pack(fill="x")
        self.folder_entry = tk.Entry(
            folder_row, textvariable=self.folder_var, bg="#191919", fg=WHITE,
            insertbackground=WHITE, relief="flat", font=("Segoe UI", 10),
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ORANGE,
        )
        self.folder_entry.pack(side="left", fill="x", expand=True, ipady=10)
        self._button(folder_row, "ESCOLHER PASTA", self.choose_folder, secondary=True).pack(side="left", padx=(9, 0))
        tk.Checkbutton(
            folder_card, text="Abrir a pasta automaticamente ao concluir",
            variable=self.open_after_var, bg=PANEL, fg=MUTED,
            activebackground=PANEL, activeforeground=WHITE,
            selectcolor="#191919", font=("Segoe UI", 9),
            cursor="hand2", bd=0, highlightthickness=0,
        ).pack(anchor="w", pady=(9, 0))

        progress_card = self._card(main, padx=20, pady=17)
        progress_top = tk.Frame(progress_card, bg=PANEL)
        progress_top.pack(fill="x")
        self._section_label(progress_top, "04  /  Progresso")
        tk.Label(progress_top, textvariable=self.percent_var, bg=PANEL, fg=ORANGE,
                 font=("Segoe UI", 12, "bold")).pack(side="right")
        self.progress_bar = ttk.Progressbar(
            progress_card, variable=self.progress_var, maximum=100,
            style="Orange.Horizontal.TProgressbar",
        )
        self.progress_bar.pack(fill="x", pady=(1, 11))
        tk.Label(progress_card, textvariable=self.title_var, bg=PANEL, fg=WHITE,
                 font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        detail = tk.Frame(progress_card, bg=PANEL)
        detail.pack(fill="x", pady=(9, 0))
        tk.Label(detail, textvariable=self.status_var, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Label(detail, text="RESTANTE", bg=PANEL, fg="#777777",
                 font=("Segoe UI", 8, "bold")).pack(side="right", padx=(16, 5))
        tk.Label(detail, textvariable=self.eta_var, bg=PANEL, fg=WHITE,
                 font=("Segoe UI", 9)).pack(side="right")
        tk.Label(detail, text="VELOCIDADE", bg=PANEL, fg="#777777",
                 font=("Segoe UI", 8, "bold")).pack(side="right", padx=(16, 5))
        tk.Label(detail, textvariable=self.speed_var, bg=PANEL, fg=WHITE,
                 font=("Segoe UI", 9)).pack(side="right")

        action_row = tk.Frame(main, bg=BG)
        action_row.pack(fill="x", pady=(1, 9))
        self.download_button = self._button(action_row, "INICIAR DOWNLOAD", self.start_download, primary=True)
        self.download_button.pack(side="left", ipady=3)
        self.cancel_button = self._button(action_row, "CANCELAR", self.cancel_download, secondary=True)
        self.cancel_button.pack(side="left", padx=(9, 0), ipady=3)
        self.cancel_button.configure(state="disabled")
        self.open_button = self._button(action_row, "ABRIR PASTA", self.open_folder, secondary=True)
        self.open_button.pack(side="right", ipady=3)

        self._build_footer(main)

    def _build_header(self):
        header = tk.Canvas(self.root, height=142, bg="#080808", highlightthickness=0)
        header.pack(fill="x")
        width = 940
        header.create_rectangle(0, 0, width, 4, fill=ORANGE, outline="")
        # Dotted cyber-network motif echoing the reference slides.
        header.create_line(540, 25, 720, 25, fill="#555555", dash=(3, 5), width=1)
        header.create_line(720, 25, 810, 82, fill="#555555", dash=(3, 5), width=1)
        header.create_line(540, 25, 540, 102, fill="#555555", dash=(3, 5), width=1)
        for x, y, r, color in [(540, 25, 4, ORANGE), (720, 25, 4, LIME), (810, 82, 5, AMBER), (540, 102, 4, LIME)]:
            header.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="")
        header.create_text(30, 42, anchor="w", text="MEDIA", fill=WHITE,
                           font=("Segoe UI", 24, "bold"))
        header.create_text(133, 42, anchor="w", text="/ DOWNLOADER", fill=ORANGE,
                           font=("Segoe UI", 24, "bold"))
        header.create_text(32, 78, anchor="w", text="YOUTUBE  •  MP4 / MP3  •  DESKTOP EDITION",
                           fill="#A6A6A6", font=("Segoe UI", 9, "bold"))
        header.create_line(30, 111, 490, 111, fill="#454545", dash=(4, 4), width=1)
        header.create_oval(30, 105, 42, 117, fill=ORANGE, outline="")
        header.create_oval(483, 105, 497, 117, fill=LIME, outline="")
        header.create_text(910, 116, anchor="e", text=f"VERSION {APP_VERSION}",
                           fill="#8C8C8C", font=("Segoe UI", 8, "bold"))

    def _build_footer(self, parent):
        footer = tk.Frame(parent, bg=BG)
        footer.pack(fill="x", pady=(3, 0))
        self.ffmpeg_indicator = tk.Label(footer, text="● FFmpeg verificando…", bg=BG,
                                         fg=AMBER, font=("Segoe UI", 8, "bold"))
        self.ffmpeg_indicator.pack(side="left")
        tk.Label(
            footer,
            text="Use apenas vídeos próprios, licenciados ou cujo download tenha sido autorizado.",
            bg=BG, fg="#777777", font=("Segoe UI", 8),
        ).pack(side="right")

    def _button(self, parent, text, command, primary=False, secondary=False, width=None):
        bg = ORANGE if primary else ("#222222" if secondary else "#191919")
        fg = "#080808" if primary else WHITE
        active_bg = "#FF783F" if primary else "#383838"
        button = tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=active_bg, activeforeground=fg,
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"), padx=16, pady=10,
            highlightthickness=1, highlightbackground=(ORANGE if primary else BORDER),
            disabledforeground="#666666",
        )
        if width:
            button.configure(width=width)
        return button

    def _refresh_ffmpeg_badge(self):
        ffmpeg_dir = find_ffmpeg()
        if ffmpeg_dir:
            self.ffmpeg_indicator.configure(text="● FFMPEG DISPONÍVEL", fg=LIME)
        else:
            self.ffmpeg_indicator.configure(text="● FFMPEG NÃO ENCONTRADO", fg=RED)

    def paste_link(self):
        try:
            self.url_var.set(self.root.clipboard_get().strip())
        except tk.TclError:
            self.status_var.set("A área de transferência está vazia.")

    def clear_link(self):
        if not self.is_downloading:
            self.url_var.set("")
            self.title_var.set("Nenhum arquivo em processamento")
            self.status_var.set("Aguardando um link do YouTube")

    def choose_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or DEFAULT_FOLDER)
        if folder:
            self.folder_var.set(folder)

    def open_folder(self):
        folder = self.folder_var.get().strip()
        if not os.path.isdir(folder):
            messagebox.showwarning("Pasta não encontrada", "Escolha uma pasta de destino existente.")
            return
        try:
            if os.name == "nt":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as exc:
            messagebox.showerror("Não foi possível abrir a pasta", str(exc))

    def _format_changed(self, _event=None):
        is_mp3 = self.format_var.get().startswith("MP3")
        self.quality_combo.configure(state="disabled" if is_mp3 else "readonly")

    def start_download(self):
        if self.is_downloading:
            return
        if yt_dlp is None:
            messagebox.showerror(
                "Componente ausente",
                "A biblioteca yt-dlp não está instalada.\n\nNo modo de desenvolvimento, execute:\npython -m pip install -U yt-dlp",
            )
            return

        url = self.url_var.get().strip()
        folder = self.folder_var.get().strip()
        if not url:
            messagebox.showwarning("Link necessário", "Cole o link de um vídeo do YouTube.")
            return
        if not is_supported_youtube_url(url):
            messagebox.showwarning("Link não reconhecido", "Informe um endereço válido do YouTube (youtube.com ou youtu.be).")
            return
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Pasta inválida", "Escolha uma pasta de destino existente.")
            return
        ffmpeg_dir = find_ffmpeg()
        if not ffmpeg_dir:
            messagebox.showerror(
                "FFmpeg não encontrado",
                "O FFmpeg é necessário para juntar áudio e vídeo e para converter MP3.\n\n"
                "Na versão compilada, ele deve vir incluído no aplicativo.\n"
                "No modo Python, instale o FFmpeg e adicione a pasta bin ao PATH.",
            )
            return

        self.cancel_event.clear()
        self.is_downloading = True
        self.progress_var.set(0)
        self.percent_var.set("0%")
        self.speed_var.set("—")
        self.eta_var.set("—")
        self.title_var.set("Preparando o download…")
        self.status_var.set("Conectando ao YouTube…")
        self.download_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.format_combo.configure(state="disabled")
        self.quality_combo.configure(state="disabled")
        self.worker = threading.Thread(
            target=self._download_worker,
            args=(url, folder, self.format_var.get(), self.quality_var.get()),
            daemon=True,
        )
        self.worker.start()

    def _build_format(self, selected_format, quality):
        height = {"1080p": 1080, "720p": 720, "480p": 480, "360p": 360}.get(quality)
        limit = f"[height<={height}]" if height else ""
        if selected_format.startswith("MP3"):
            return "bestaudio/best", True, [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }]
        if selected_format.startswith("MP4 compatível"):
            # Only select AVC/H.264 video streams, avoiding AV1/VP9 in this mode.
            fmt = (
                f"bestvideo[ext=mp4][vcodec^=avc1]{limit}+bestaudio[ext=m4a]/"
                f"best[ext=mp4][vcodec^=avc1]{limit}"
            )
            return fmt, False, []
        fmt = f"bestvideo{limit}+bestaudio/best{limit}"
        return fmt, False, []

    def _download_worker(self, url, folder, selected_format, quality):
        ffmpeg_dir = find_ffmpeg()
        fmt, is_mp3, postprocessors = self._build_format(selected_format, quality)

        def progress_hook(data):
            if self.cancel_event.is_set():
                raise yt_dlp.utils.DownloadError("Download cancelado pelo usuário.")
            state = data.get("status")
            if state == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                got = data.get("downloaded_bytes", 0)
                pct = min(99.9, got / total * 100) if total else 0
                self.events.put(("progress", pct, data.get("speed"), data.get("eta"), data.get("filename")))
            elif state == "finished":
                self.events.put(("status", "Download recebido; processando mídia…"))

        options = {
            "format": fmt,
            "outtmpl": os.path.join(folder, "%(title).150B [%(id)s].%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "color": False,
            "progress_hooks": [progress_hook],
            "postprocessors": postprocessors,
            "windowsfilenames": True,
            "continuedl": True,
            "retries": 3,
            "fragment_retries": 3,
            "ffmpeg_location": ffmpeg_dir,
            "overwrites": False,
        }
        if not is_mp3:
            options["merge_output_format"] = "mp4"
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=False)
                title = info.get("title") or "Vídeo"
                duration = format_duration(info.get("duration"))
                self.events.put(("title", title, duration))
                if self.cancel_event.is_set():
                    raise yt_dlp.utils.DownloadError("Download cancelado pelo usuário.")
                ydl.download([url])
                # yt-dlp writes the final filename to its info dict; prepare a best-effort path.
                try:
                    final_info = ydl.sanitize_info(info)
                    self.events.put(("complete", title, folder, "MP3" if is_mp3 else "MP4", final_info.get("id")))
                except Exception:
                    self.events.put(("complete", title, folder, "MP3" if is_mp3 else "MP4", None))
        except Exception as exc:
            if self.cancel_event.is_set():
                self.events.put(("cancelled",))
            else:
                self.events.put(("error", str(exc)))

    def cancel_download(self):
        if self.is_downloading:
            self.cancel_event.set()
            self.status_var.set("Solicitando cancelamento…")
            self.cancel_button.configure(state="disabled")

    def _save_history(self, title, folder, file_format, video_id):
        try:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            history = []
            if self.history_path.exists():
                history = json.loads(self.history_path.read_text(encoding="utf-8"))
            history.insert(0, {
                "title": title,
                "folder": folder,
                "format": file_format,
                "video_id": video_id,
                "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            self.history_path.write_text(json.dumps(history[:20], ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _reset_controls(self):
        self.is_downloading = False
        self.download_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        self.format_combo.configure(state="readonly")
        self._format_changed()

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "progress":
                    _, pct, speed, eta, filename = event
                    self.progress_var.set(pct)
                    self.percent_var.set(f"{pct:.1f}%")
                    self.speed_var.set(f"{format_bytes(speed)}/s" if speed else "—")
                    self.eta_var.set(format_duration(eta) if eta is not None else "—")
                    self.status_var.set("Baixando mídia…")
                elif kind == "status":
                    self.status_var.set(event[1])
                elif kind == "title":
                    _, title, duration = event
                    self.title_var.set(f"{title}  ·  {duration}")
                    self.status_var.set("Informações recebidas; iniciando…")
                elif kind == "complete":
                    _, title, folder, file_format, video_id = event
                    self.progress_var.set(100)
                    self.percent_var.set("100%")
                    self.speed_var.set("—")
                    self.eta_var.set("—")
                    self.status_var.set("Concluído")
                    self.title_var.set(title)
                    self._save_history(title, folder, file_format, video_id)
                    self._reset_controls()
                    messagebox.showinfo(
                        "Download concluído",
                        f"O processamento terminou.\n\nFormato: {file_format}\nPasta: {folder}\n\nConfira o arquivo na pasta de destino.",
                    )
                    if self.open_after_var.get():
                        self.open_folder()
                elif kind == "cancelled":
                    self.status_var.set("Operação cancelada pelo usuário.")
                    self._reset_controls()
                elif kind == "error":
                    self.status_var.set("Não foi possível concluir.")
                    self._reset_controls()
                    messagebox.showerror("Falha no processamento", event[1])
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)


def main():
    root = tk.Tk()
    app = MediaDownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
