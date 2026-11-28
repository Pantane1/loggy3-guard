import ctypes
import os
import sys
import threading
import tkinter as tk
import winsound
from PIL import Image, ImageTk, ImageSequence

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
KEYEVENTF_KEYUP = 0x0002
VK_F15 = 0x7E
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]

class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]

class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("u", _INPUT_UNION),
    ]

def send_keepalive():
    kb_down = INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=VK_F15, dwFlags=0))
    kb_up = INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=VK_F15, dwFlags=KEYEVENTF_KEYUP))
    m_right = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=1, dy=0, dwFlags=MOUSEEVENTF_MOVE))
    m_left = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=-1, dy=0, dwFlags=MOUSEEVENTF_MOVE))

    arr = (INPUT * 4)(kb_down, kb_up, m_right, m_left)
    ctypes.windll.user32.SendInput(4, arr, ctypes.sizeof(INPUT))

def get_idle_seconds() -> float:
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return max(0.0, millis / 1000.0)
    return 0.0

class LoggyWatchdog:
    LIMIT_SECONDS = 180
    WARNING_SECONDS = 150
    ACTIVE_GRACE = 1.5

    def __init__(self):
        base_dir = getattr(sys, "_MEIPASS", os.path.expanduser("~"))
        self.media_dir = os.path.join(base_dir, "loggy_media")
        self.root = tk.Tk()
        self.root.title("Loggy3 Guard v2.0.0")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        self.is_fullscreen = False
        self.keep_awake = True  # Starts ON by default; press K to toggle
        self.mini_geometry = "255x56+20+20"
        self.root.geometry(self.mini_geometry)

        self.alarm_playing = False
        self.flash_state = False
        self._photo_ref = None
        self._cached_key = None
        self.gif_index = 0

        # Active starts GREEN (#16A34A)
        self.mini_frame = tk.Frame(self.root, bg="#16A34A")
        self.mini_label = tk.Label(
            self.mini_frame,
            text="ACTIVE [KA]  |  03:00",
            font=("Segoe UI", 11, "bold"),
            fg="#FFFFFF",
            bg="#16A34A",
            padx=12,
            pady=12,
        )
        self.mini_label.pack(fill="both", expand=True)
        self.full_canvas = tk.Canvas(self.root, bg="#09090B", highlightthickness=0)

        for widget in (self.mini_label, self.full_canvas):
            widget.bind("<Double-Button-1>", self.toggle_fullscreen)
            widget.bind("<Button-3>", lambda e: self.root.destroy())

        self.mini_label.bind("<Button-1>", self.start_move)
        self.mini_label.bind("<B1-Motion>", self.do_move)
        self.root.bind("<Escape>", lambda e: self.is_fullscreen and self.toggle_fullscreen())
        self.root.bind("<f>", self.toggle_fullscreen)
        self.root.bind("<F>", self.toggle_fullscreen)
        self.root.bind("<k>", self.toggle_keep_awake)
        self.root.bind("<K>", self.toggle_keep_awake)

        self.mini_frame.pack(fill="both", expand=True)
        self.load_assets()
        self.update_loop()

    def toggle_keep_awake(self, event=None):
        self.keep_awake = not self.keep_awake

    def load_gif(self, filename):
        path = os.path.join(self.media_dir, filename)
        if os.path.isfile(path):
            img = Image.open(path)
            return [f.copy().convert("RGB") for f in ImageSequence.Iterator(img)]
        return []

    def load_assets(self):
        throne_file = os.path.join(self.media_dir, "throne.png")
        self.throne_img = Image.open(throne_file).convert("RGB") if os.path.isfile(throne_file) else None
        self.car_frames = self.load_gif("car.gif")
        self.red_frames = self.load_gif("dollars.gif")

    def start_move(self, event):
        if not self.is_fullscreen:
            self._x, self._y = event.x, event.y

    def do_move(self, event):
        if not self.is_fullscreen:
            x = self.root.winfo_x() + (event.x - self._x)
            y = self.root.winfo_y() + (event.y - self._y)
            self.mini_geometry = f"255x56+{x}+{y}"
            self.root.geometry(self.mini_geometry)

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self._cached_key = None
        if self.is_fullscreen:
            self.mini_frame.pack_forget()
            w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")
            self.full_canvas.pack(fill="both", expand=True)
            self.root.focus_force()
        else:
            self.full_canvas.pack_forget()
            self.root.geometry(self.mini_geometry)
            self.mini_frame.pack(fill="both", expand=True)

    def trigger_beep(self):
        if self.alarm_playing:
            return
        self.alarm_playing = True
        def worker():
            try:
                winsound.Beep(1250, 220)
            finally:
                self.alarm_playing = False
        threading.Thread(target=worker, daemon=True).start()

    def fit_image(self, pil_img, w, h):
        iw, ih = pil_img.size
        scale = max(w / iw, h / ih)
        nw, nh = int(iw * scale), int(ih * scale)
        resized = pil_img.resize((nw, nh), Image.Resampling.BILINEAR)
        left, top = (nw - w) // 2, (nh - h) // 2
        return resized.crop((left, top, left + w, top + h))

    def render_fullscreen(self, state, timer_str, remaining, suffix):
        w = max(1, self.full_canvas.winfo_width())
        h = max(1, self.full_canvas.winfo_height())
        self.full_canvas.delete("all")

        if state == "ACTIVE":
            if self.throne_img:
                if self._cached_key != ("ACTIVE", w, h):
                    self._photo_ref = ImageTk.PhotoImage(self.fit_image(self.throne_img, w, h))
                    self._cached_key = ("ACTIVE", w, h)
                self.full_canvas.create_image(0, 0, anchor="nw", image=self._photo_ref)
            badge_bg, badge_fg, status_txt = "#16A34A", "#FFFFFF", f"ACTIVE{suffix}  |  {timer_str}"

        elif state == "IDLE":
            if self.car_frames:
                frame = self.car_frames[self.gif_index % len(self.car_frames)]
                self.gif_index += 1
                self._photo_ref = ImageTk.PhotoImage(self.fit_image(frame, w, h))
                self.full_canvas.create_image(0, 0, anchor="nw", image=self._photo_ref)
            badge_bg, badge_fg, status_txt = "#FACC15", "#111111", f"IDLE{suffix}  |  {timer_str}"

        else:
            if self.red_frames:
                frame = self.red_frames[self.gif_index % len(self.red_frames)]
                self.gif_index += 1
                self._photo_ref = ImageTk.PhotoImage(self.fit_image(frame, w, h))
                self.full_canvas.create_image(0, 0, anchor="nw", image=self._photo_ref)
            border_color = "#EF4444" if self.flash_state else "#7F1D1D"
            self.full_canvas.create_rectangle(6, 6, w - 6, h - 6, outline=border_color, width=14)
            badge_bg = "#DC2626" if self.flash_state else "#7F1D1D"
            badge_fg = "#FFFFFF"
            status_txt = f"{'MOVE NOW!' if remaining > 0 else 'CUTOFF HIT!'}  |  {timer_str}"

        self.full_canvas.create_rectangle(w - 310, 24, w - 24, 82, fill=badge_bg, outline="")
        self.full_canvas.create_text(w - 167, 53, text=status_txt, font=("Segoe UI", 14, "bold"), fill=badge_fg)
        self.full_canvas.create_text(w - 167, 100, text="F: Fullscreen | K: Keep-Awake | ESC: Mini", font=("Segoe UI", 10), fill="#E4E4E7")

    def update_loop(self):
        idle = get_idle_seconds()

        if self.keep_awake and idle >= self.WARNING_SECONDS:
            send_keepalive()
            idle = get_idle_seconds()

        remaining = max(0, int(self.LIMIT_SECONDS - idle))
        mins, secs = divmod(remaining, 60)
        timer_str = f"{mins:02d}:{secs:02d}"
        suffix = " [KA]" if self.keep_awake else ""

        if idle < self.ACTIVE_GRACE:
            state = "ACTIVE"
            self.mini_label.config(text=f"ACTIVE{suffix}  |  {timer_str}", bg="#16A34A", fg="#FFFFFF")
        elif idle < self.WARNING_SECONDS:
            state = "IDLE"
            self.mini_label.config(text=f"IDLE{suffix}  |  {timer_str}", bg="#FACC15", fg="#111111")
        else:
            state = "RED"
            self.flash_state = not self.flash_state
            bg_color = "#DC2626" if self.flash_state else "#7F1D1D"
            status = "MOVE NOW!" if remaining > 0 else "CUTOFF HIT!"
            self.mini_label.config(text=f"{status}  |  {timer_str}", bg=bg_color, fg="#FFFFFF")
            self.trigger_beep()

        if self.is_fullscreen:
            self.render_fullscreen(state, timer_str, remaining, suffix)

        delay = 50 if (self.is_fullscreen and state in ("IDLE", "RED")) else 250
        self.root.after(delay, self.update_loop)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    LoggyWatchdog().run()
