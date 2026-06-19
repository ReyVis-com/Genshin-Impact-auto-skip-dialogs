import tkinter as tk
from tkinter import messagebox
import keyboard
import time
import random
import threading
import ctypes
import sys

# ====================================================================
# Низкоуровневая эмуляция DirectInput
# ====================================================================
SendInput = ctypes.windll.user32.SendInput
PUL = ctypes.POINTER(ctypes.c_ulong)

class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_short),
                ("wParamH", ctypes.c_ushort)]

class MouseInput(ctypes.Structure):
    _fields_ =[("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput),
                ("mi", MouseInput),
                ("hi", HardwareInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong),
                ("ii", Input_I)]

F_SCANCODE = 0x21

def press_key(hexKeyCode):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    ii_.ki = KeyBdInput(0, hexKeyCode, 0x0008, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

def release_key(hexKeyCode):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    ii_.ki = KeyBdInput(0, hexKeyCode, 0x0008 | 0x0002, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(1), ii_)
    SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))

def tap_f():
    press_key(F_SCANCODE)
    time.sleep(random.uniform(0.01, 0.03))
    release_key(F_SCANCODE)

# ====================================================================
# GUI Приложение
# ====================================================================
class AutoLooterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Genshin Auto-Looter")
        self.root.geometry("320x350")
        self.root.resizable(False, False)
        # Окно поверх остальных (удобно для игр)
        self.root.attributes('-topmost', True)

        self.is_spamming = False
        self.is_running = True

        self.setup_ui()
        self.setup_hotkeys()

        # Запуск фонового потока
        self.thread = threading.Thread(target=self.spammer_loop, daemon=True)
        self.thread.start()

        # Обработка закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_ui(self):
        # Заголовок
        tk.Label(self.root, text="Genshin Auto-Looter", font=("Helvetica", 16, "bold")).pack(pady=10)

        # Статус
        self.status_label = tk.Label(self.root, text="Статус: ПАУЗА", font=("Helvetica", 14), fg="red")
        self.status_label.pack(pady=5)

        # Настройки задержки
        frame_settings = tk.Frame(self.root)
        frame_settings.pack(pady=10)

        tk.Label(frame_settings, text="Мин. задержка (сек):").grid(row=0, column=0, padx=5, pady=5)
        self.min_delay_var = tk.StringVar(value="0.05")
        tk.Entry(frame_settings, textvariable=self.min_delay_var, width=8).grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_settings, text="Макс. задержка (сек):").grid(row=1, column=0, padx=5, pady=5)
        self.max_delay_var = tk.StringVar(value="0.12")
        tk.Entry(frame_settings, textvariable=self.max_delay_var, width=8).grid(row=1, column=1, padx=5, pady=5)

        # Кнопка в интерфейсе
        self.toggle_btn = tk.Button(self.root, text="Запустить (F8)", font=("Helvetica", 12), bg="#4CAF50", fg="white", command=self.toggle_spammer_ui)
        self.toggle_btn.pack(pady=15, fill="x", padx=40)

        # Инструкция
        info_text = "F8 - Старт / Пауза\nF9 - Закрыть программу\n\nЗапускайте от имени Администратора!"
        tk.Label(self.root, text=info_text, justify="center", fg="gray").pack(pady=5)

    def setup_hotkeys(self):
        keyboard.add_hotkey('f8', self.toggle_spammer_hotkey)
        keyboard.add_hotkey('f9', self.on_closing)

    def update_ui_state(self):
        # Метод для обновления UI (вызывается безопасно для потока Tkinter)
        if self.is_spamming:
            self.status_label.config(text="Статус: РАБОТАЕТ", fg="green")
            self.toggle_btn.config(text="Пауза (F8)", bg="#f44336")
        else:
            self.status_label.config(text="Статус: ПАУЗА", fg="red")
            self.toggle_btn.config(text="Запустить (F8)", bg="#4CAF50")

    def toggle_spammer_hotkey(self):
        self.is_spamming = not self.is_spamming
        # Передаем обновление UI в главный поток
        self.root.after(0, self.update_ui_state)

    def toggle_spammer_ui(self):
        self.is_spamming = not self.is_spamming
        self.update_ui_state()

    def get_delays(self):
        try:
            min_d = float(self.min_delay_var.get())
            max_d = float(self.max_delay_var.get())
            if min_d > max_d:
                min_d, max_d = max_d, min_d
            return min_d, max_d
        except ValueError:
            return 0.05, 0.12  # Возврат по умолчанию при ошибке ввода

    def spammer_loop(self):
        while self.is_running:
            if self.is_spamming:
                tap_f()
                min_delay, max_delay = self.get_delays()
                time.sleep(random.uniform(min_delay, max_delay))
            else:
                time.sleep(0.01)

    def on_closing(self):
        self.is_running = False
        keyboard.unhook_all()
        # Закрываем окно через главный поток
        self.root.after(0, self.root.destroy)
        sys.exit()

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = AutoLooterApp(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Ошибка", f"Произошла ошибка:\n{e}")