"""عبده - modified from Open Interface by Amber Sahdev (GPL-3.0). See README.txt."""
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from core import Core
from voice import Listener

HERE = Path(__file__).resolve().parent
SETTINGS = Path.home() / ".abdo" / "settings.json"
BG, CARD, BLUE, LIGHT, WHITE = "#081226", "#10213f", "#1e6bff", "#6fb1ff", "#ffffff"
DEFAULT_MODEL = "gemini-flash-lite-latest"
FONT = "Segoe UI"


def load_settings():
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data):
    SETTINGS.parent.mkdir(exist_ok=True)
    SETTINGS.write_text(json.dumps(data), encoding="utf-8")


def button(parent, text, command, color=BLUE):
    return tk.Button(parent, text=text, command=command, bg=color, fg=WHITE, activebackground=LIGHT,
                     relief="flat", font=(FONT, 12, "bold"), padx=14, pady=5, cursor="hand2")


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("عبده")
        self.root.configure(bg=BG)
        w, h = 380, 430
        self.root.geometry(f"{w}x{h}+{self.root.winfo_screenwidth() - w - 20}+60")
        self.root.attributes("-topmost", True)
        try:
            self.icon = tk.PhotoImage(file=str(HERE / "icon.png"))
            self.root.iconphoto(True, self.icon)
            self.logo = self.icon.subsample(2, 2)
            tk.Label(self.root, image=self.logo, bg=BG).pack(pady=(14, 4))
        except tk.TclError:
            pass
        tk.Label(self.root, text="عبده", bg=BG, fg=WHITE, font=(FONT, 22, "bold")).pack()
        self.message = tk.Label(self.root, text="شو بدك أعمللك؟", bg=CARD, fg=LIGHT, font=(FONT, 12),
                                wraplength=320, height=4, justify="center")
        self.message.pack(fill="x", padx=18, pady=10)
        self.entry = tk.Entry(self.root, font=(FONT, 13), justify="right", bg=CARD, fg=WHITE,
                              insertbackground=WHITE, relief="flat")
        self.entry.pack(fill="x", padx=18, ipady=7)
        self.entry.bind("<Return>", lambda e: self.submit())
        row = tk.Frame(self.root, bg=BG)
        row.pack(pady=12)
        button(row, "نفّذ", self.submit).pack(side="right", padx=4)
        self.mic = button(row, "🎤 شغّل الصوت", self.toggle_voice, CARD)
        self.mic.pack(side="right", padx=4)
        button(row, "وقف", self.stop, "#c0392b").pack(side="right", padx=4)
        button(self.root, "⚙ الإعدادات", self.settings_window, BG).pack()

        self.events = queue.Queue()  # everything from worker threads goes through here
        self.core = Core(self.status, self.confirm)
        self.listener = Listener(lambda c: self.events.put(("command", c)), self.core.stop, self.status)
        self.load_brain()
        self.root.after(100, self.poll)

    def status(self, text):
        self.events.put(("status", text))

    def confirm(self, what):
        answer, ready = [False], threading.Event()
        self.events.put(("confirm", (what, answer, ready)))
        ready.wait()
        return answer[0]

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "status":
                self.message.config(text=value)
            elif kind == "command":
                self.run_command(value)
            else:
                what, answer, ready = value
                self.root.deiconify()
                answer[0] = messagebox.askyesno("عبده", f"هاي خطوة حساسة:\n{what}\n\nأكمل؟", default="no")
                if answer[0]:  # give focus back to the target window
                    self.root.iconify()
                    self.root.after(600, ready.set)
                    continue
                ready.set()
        if self.mic.cget("text") != "🎤 شغّل الصوت" and not self.listener.running:
            self.mic.config(text="🎤 شغّل الصوت", bg=CARD)
        self.root.after(100, self.poll)

    def load_brain(self):
        s = load_settings()
        self.core.brain = None
        if not s.get("api_key"):
            self.status("أول مرة؟ افتح الإعدادات وحط مفتاح Gemini")
            return
        try:
            from brain import Brain
            self.core.brain = Brain(s["api_key"], s.get("model") or DEFAULT_MODEL)
            self.status("جاهز. شو بدك أعمللك؟")
        except Exception as e:
            self.status(f"في مشكلة بالتشغيل: {e}")

    def submit(self):
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self.run_command(text)

    def run_command(self, text):
        self.status(text)
        if self.core.brain:
            self.root.iconify()  # so the window does not cover the screen
            self.root.after(500, lambda: self.core.start(text))
            self.root.after(1000, self.watch)
        else:
            self.core.start(text)

    def watch(self):
        """Bring the window back when the task is over."""
        busy = any(t.name.endswith("(execute)") and t.is_alive() for t in threading.enumerate())
        if busy:
            self.root.after(500, self.watch)
        else:
            self.root.deiconify()

    def stop(self):
        self.core.stop()
        self.status("وقفت")

    def toggle_voice(self):
        on = self.listener.toggle()
        self.mic.config(text="🎤 الصوت شغّال" if on else "🎤 شغّل الصوت", bg=BLUE if on else CARD)

    def settings_window(self):
        s = load_settings()
        win = tk.Toplevel(self.root, bg=BG, padx=18, pady=14)
        win.title("الإعدادات")
        win.attributes("-topmost", True)
        fields = {}
        for name, label, value, hide in (("api_key", "مفتاح Gemini", s.get("api_key", ""), "•"),
                                         ("model", "الموديل", s.get("model", DEFAULT_MODEL), "")):
            tk.Label(win, text=label, bg=BG, fg=WHITE, font=(FONT, 11)).pack(pady=(8, 2))
            e = tk.Entry(win, width=42, show=hide, font=(FONT, 11))
            e.insert(0, value)
            e.bind("<Control-KeyPress>", lambda ev: ev.widget.event_generate("<<Paste>>")
                   if ev.keycode == 86 and ev.keysym.lower() != "v" else None)  # Ctrl+V on Arabic layout
            e.pack(ipady=4)
            fields[name] = e

        def save():
            save_settings({k: e.get().strip() for k, e in fields.items()})
            win.destroy()
            self.load_brain()

        button(win, "حفظ", save).pack(pady=12)


if __name__ == "__main__":
    App().root.mainloop()
