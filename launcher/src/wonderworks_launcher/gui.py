"""Accessible Tkinter wizard for people who never need to open a terminal."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .config import (
    LauncherConfig,
    LauncherError,
    default_install_dir,
    find_installation,
)
from .installer import Installer
from .runtime import WonderworksRuntime

AGAVE = "#173f35"
CREAM = "#f6f1e7"
AMBER = "#b86432"


class Wizard(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Wonderworks Setup")
        self.geometry("860x620")
        self.minsize(720, 540)
        self.configure(bg=CREAM)
        self.config_data = find_installation()
        self.events: queue.Queue[tuple] = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self.retry_action = None
        self._styles()
        self.body = ttk.Frame(self, style="Cream.TFrame")
        self.body.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self._poll)
        self.dashboard() if self.config_data else self.welcome()

    def _styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Cream.TFrame", background=CREAM)
        style.configure("Green.TFrame", background=AGAVE)
        style.configure(
            "Title.TLabel",
            background=CREAM,
            foreground=AGAVE,
            font=("Segoe UI", 26, "bold"),
        )
        style.configure(
            "Head.TLabel",
            background=CREAM,
            foreground=AGAVE,
            font=("Segoe UI", 16, "bold"),
        )
        style.configure(
            "Text.TLabel", background=CREAM, foreground="#263c35", font=("Segoe UI", 11)
        )
        style.configure(
            "Small.TLabel", background=CREAM, foreground="#52645d", font=("Segoe UI", 9)
        )
        style.configure(
            "Brand.TLabel",
            background=AGAVE,
            foreground="#fff8e8",
            font=("Segoe UI", 22, "bold"),
        )
        style.configure(
            "BrandText.TLabel",
            background=AGAVE,
            foreground="#e7dec9",
            font=("Segoe UI", 11),
        )
        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=(18, 12),
            background=AMBER,
            foreground="white",
        )
        style.map("Primary.TButton", background=[("active", "#93491f")])
        style.configure("Secondary.TButton", font=("Segoe UI", 10), padding=(14, 10))
        style.configure(
            "TCheckbutton",
            background=CREAM,
            foreground="#263c35",
            font=("Segoe UI", 10),
        )
        style.configure("TEntry", padding=8)
        style.configure(
            "Cream.Horizontal.TProgressbar",
            troughcolor="#ded8cc",
            background=AMBER,
            borderwidth=0,
            thickness=16,
        )

    def clear(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        self.page = ttk.Frame(self.body, style="Cream.TFrame", padding=36)
        self.page.pack(fill="both", expand=True)

    def label(self, text: str, style: str = "Text.TLabel", **kwargs) -> ttk.Label:
        label = ttk.Label(
            self.page, text=text, style=style, wraplength=740, justify="left", **kwargs
        )
        label.pack(anchor="w", pady=5)
        return label

    def buttons(self, items: list[tuple[str, object, str]]) -> None:
        row = ttk.Frame(self.page, style="Cream.TFrame")
        row.pack(fill="x", pady=20)
        for text, command, style in items:
            ttk.Button(row, text=text, command=command, style=style).pack(
                side="left", padx=(0, 10)
            )

    def header(self, eyebrow: str, title: str) -> None:
        self.label(eyebrow.upper(), "Small.TLabel")
        self.label(title, "Title.TLabel")

    def welcome(self) -> None:
        if self.busy:
            return
        self.clear()
        self.header("Magic Lantern · Starter Kit", "Let’s set up Wonderworks.")
        self.label(
            "One wizard prepares Godot, the demo, your local app, and private AI. "
            "No terminal, Git, GitHub account, or administrator access needed."
        )
        self.label(
            "First-time setup needs internet and about 12 GB of free space. "
            "You can pause by cancelling; completed downloads are kept.",
            "Small.TLabel",
        )
        form = ttk.Frame(self.page, style="Cream.TFrame")
        form.pack(fill="x", pady=18)
        ttk.Label(form, text="Install folder", style="Head.TLabel").pack(anchor="w")
        row = ttk.Frame(form, style="Cream.TFrame")
        row.pack(fill="x", pady=8)
        self.folder = tk.StringVar(value=str(default_install_dir()))
        ttk.Entry(row, textvariable=self.folder).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(
            row, text="Browse…", style="Secondary.TButton", command=self.browse
        ).pack(side="left", padx=(8, 0))
        self.include_ai = tk.BooleanVar(value=True)
        self.shortcut = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            form,
            variable=self.include_ai,
            text="Full setup: include the private AI assistant (recommended; large download)",
        ).pack(anchor="w", pady=6)
        ttk.Checkbutton(
            form, variable=self.shortcut, text="Create a Desktop shortcut"
        ).pack(anchor="w", pady=6)
        self.buttons([("Install Wonderworks", self.install, "Primary.TButton")])
        self.label(
            "Windows 10/11 · 64-bit. All large app files stay in the folder you choose.",
            "Small.TLabel",
        )

    def browse(self) -> None:
        chosen = filedialog.askdirectory(parent=self, mustexist=False)
        if chosen:
            self.folder.set(chosen)

    def install(self) -> None:
        config = LauncherConfig(Path(self.folder.get()).expanduser().resolve())
        self._start_install(config, self.include_ai.get(), self.shortcut.get())

    def _start_install(
        self, config: LauncherConfig, include_ai: bool, shortcut: bool = True
    ) -> None:
        self.pending_config = config
        self.progress_screen("Setting up Wonderworks")

        def work() -> None:
            try:
                result = Installer(
                    config,
                    include_ai=include_ai,
                    desktop_shortcut=shortcut,
                    report=self._report,
                    cancel=self.cancel,
                ).run()
                self.events.put(("installed", result))
            except Exception as exc:  # noqa: BLE001 - report all worker failures to the GUI
                self.events.put(("error", exc, traceback.format_exc()))

        self._begin(work, lambda: self._start_install(config, include_ai, shortcut))

    def dashboard(self) -> None:
        if not self.config_data:
            return self.welcome()
        self.clear()
        self.header("Your local creative studio", "Welcome back to Wonderworks.")
        ready = self.config_data.ai_ready
        self.label(
            "Private AI is ready."
            if ready
            else "The app is installed. Finish private AI setup to use the assistant.",
            "Head.TLabel",
        )
        self.label(f"Installed in: {self.config_data.install_dir}", "Small.TLabel")
        actions = []
        if ready:
            actions.append(("Open Wonderworks", self.open_runtime, "Primary.TButton"))
        else:
            actions.append(("Finish AI setup", self.finish_ai, "Primary.TButton"))
        actions.extend(
            [
                ("Repair setup", self.finish_ai, "Secondary.TButton"),
                ("Open install folder", self.open_folder, "Secondary.TButton"),
            ]
        )
        self.buttons(actions)
        self.label(
            "The wizard starts the demo and opens a private Stage Studio address in your browser. "
            "Keep the Godot window open while you create. Every change still needs your approval."
        )

    def finish_ai(self) -> None:
        if self.config_data:
            self._start_install(self.config_data, True)

    def open_folder(self) -> None:
        if self.config_data:
            os.startfile(self.config_data.install_dir)  # type: ignore[attr-defined]

    def active_root(self) -> Path:
        config = self.config_data or getattr(self, "pending_config", None)
        return config.install_dir if config else default_install_dir()

    def open_logs(self) -> None:
        root = self.active_root()
        (root / "logs").mkdir(parents=True, exist_ok=True)
        os.startfile(root / "logs")  # type: ignore[attr-defined]

    def open_runtime(self) -> None:
        if not self.config_data:
            return
        config = self.config_data
        self.progress_screen("Lighting the lantern")

        def work() -> None:
            try:
                url = WonderworksRuntime(config, self._report, self.cancel).open()
                self.events.put(("running", url))
            except Exception as exc:  # noqa: BLE001 - report all worker failures to the GUI
                self.events.put(("error", exc, traceback.format_exc()))

        self._begin(work, self.open_runtime)

    def progress_screen(self, title: str) -> None:
        self.clear()
        self.header("Please keep this window open", title)
        self.status = self.label("Getting ready…", "Head.TLabel")
        self.bar = ttk.Progressbar(
            self.page,
            style="Cream.Horizontal.TProgressbar",
            maximum=100,
            mode="indeterminate",
        )
        self.bar.pack(fill="x", pady=18)
        self.bar.start(12)
        self.detail = tk.Text(
            self.page,
            height=12,
            wrap="word",
            state="disabled",
            bg="#fffdf8",
            fg="#263c35",
            relief="flat",
            font=("Consolas", 9),
            padx=12,
            pady=12,
        )
        self.detail.pack(fill="both", expand=True)
        self.buttons([("Cancel", self.cancel_work, "Secondary.TButton")])

    def _begin(self, work, retry) -> None:
        self.cancel = threading.Event()
        self.busy = True
        self.retry_action = retry
        threading.Thread(target=work, name="Wonderworks setup", daemon=True).start()

    def _report(self, kind: str, message: str, fraction: float | None) -> None:
        self.events.put(("progress", kind, message, fraction))

    def _poll(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "progress":
                    _, stage, message, fraction = event
                    self._progress(stage, message, fraction)
                elif kind == "installed":
                    self.busy = False
                    self.config_data = event[1]
                    self.ready()
                elif kind == "running":
                    self.busy = False
                    self.running()
                elif kind == "error":
                    self.busy = False
                    self.error(event[1], event[2])
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _progress(self, kind: str, message: str, fraction: float | None) -> None:
        if not hasattr(self, "status") or not self.status.winfo_exists():
            return
        self.status.configure(text=message)
        if fraction is not None:
            self.bar.stop()
            self.bar.configure(
                mode="determinate", value=max(0, min(100, fraction * 100))
            )
        elif self.bar.cget("mode") != "indeterminate":
            self.bar.configure(mode="indeterminate")
            self.bar.start(12)
        if kind in ("stage", "done", "check"):
            self.detail.configure(state="normal")
            self.detail.insert("end", message + "\n")
            self.detail.see("end")
            self.detail.configure(state="disabled")

    def cancel_work(self) -> None:
        if self.busy:
            self.cancel.set()
            self.status.configure(
                text="Cancelling safely… Your completed downloads will be kept."
            )

    def ready(self) -> None:
        self.clear()
        self.header(
            "Setup complete",
            "Wonderworks is ready."
            if self.config_data.ai_ready
            else "The app is installed.",
        )
        self.label("Your starter kit and local tools are in place.", "Head.TLabel")
        if self.config_data.ai_ready:
            self.label(
                "Choose Open Wonderworks to start the demo and your private Stage Studio. "
                "You can close this wizard after it opens; keep the Godot demo window open."
            )
            self.buttons(
                [
                    ("Open Wonderworks", self.open_runtime, "Primary.TButton"),
                    ("Finish", self.destroy, "Secondary.TButton"),
                ]
            )
        else:
            self.label(
                "You chose app-only setup. Return here and choose Finish AI setup before "
                "using the assistant. The large AI engine and model are not installed yet."
            )
            self.buttons(
                [
                    ("Finish AI setup", self.finish_ai, "Primary.TButton"),
                    ("Finish", self.destroy, "Secondary.TButton"),
                ]
            )

    def running(self) -> None:
        self.clear()
        self.header("Stage Studio is open", "Make something wonderful.")
        self.label(
            "Wonderworks opened in your browser. Describe a small change, read the approval card, "
            "then approve only the change you want.",
            "Head.TLabel",
        )
        self.label(
            "Keep the Godot demo window open. You can close this launcher; double-click "
            "Wonderworks again whenever you want to return."
        )
        self.buttons(
            [
                ("Open Stage Studio again", self.open_runtime, "Primary.TButton"),
                ("Finish", self.destroy, "Secondary.TButton"),
            ]
        )

    def error(self, error: BaseException, details: str) -> None:
        log = self.active_root() / "logs" / "launcher-error.log"
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("a", encoding="utf-8") as stream:
                stream.write(details + "\n")
        except OSError:
            pass
        self.clear()
        self.header("Setup needs another try", "We couldn’t finish that step.")
        message = (
            str(error)
            if isinstance(error, LauncherError)
            else (
                "Wonderworks hit an unexpected problem. Your files are kept; choose Retry or open the logs."
            )
        )
        self.label(message, "Head.TLabel")
        self.label(
            "Nothing was installed outside your chosen Wonderworks folder except the optional "
            "Desktop shortcut and a small settings file. Completed downloads are reused."
        )
        actions = []
        if self.retry_action:
            actions.append(("Retry", self.retry_action, "Primary.TButton"))
        actions.extend(
            [
                ("Open setup logs", self.open_logs, "Secondary.TButton"),
                (
                    "Back",
                    self.dashboard if self.config_data else self.welcome,
                    "Secondary.TButton",
                ),
            ]
        )
        self.buttons(actions)

    def close(self) -> None:
        if self.busy:
            if not messagebox.askyesno(
                "Cancel setup?",
                "Cancel the current step? Completed downloads "
                "will be kept for next time.",
                parent=self,
            ):
                return
            self.cancel.set()
            self.after(500, self.destroy)
        else:
            self.destroy()


def main() -> None:
    Wizard().mainloop()
