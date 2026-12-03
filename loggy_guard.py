import ctypes
import random
import threading
import time
import tkinter as tk
from datetime import datetime, timezone, timedelta
from pathlib import Path
import winsound

try:
    import cv2
    from PIL import Image, ImageTk
    HAS_MEDIA = True
except ImportError:
    HAS_MEDIA = False

# --- Configuration ---
EAT = timezone(timedelta(hours=3))
IDLE_LIMIT_SEC = 180          # Loggy3 3-minute idle cutoff
RED_ZONE_SEC = 150            # Last 30s (150s -> 180s) triggers red alert
YELLOW_ZONE_SEC = 90          # 90s -> 149s triggers yellow warning
MAX_PULSE_SEC = 142.0         # Strictly less than 2m 30s (150s)
MIN_PULSE_SEC = 35.0          # Natural minimum gap between keep-alive signals
CUTOFF_HOUR = 2               # 02:30 AM EAT hard stop before 03:00 AM EAT (00:00 UTC) reset
CUTOFF_MINUTE = 30
RESET_SAFE_MINUTE = 5         # Re-enables KA after 03:05 AM EAT

MEDIA_DIR = Path.home() / "loggy_media"
TRANS_KEY = "#010203"         # Transparency key for true circular window
BADGE_SIZE = 54               # Diameter in pixels

# Colors (Green / Yellow / Red / Cutoff palette)
BG_GREEN = "#14532d"
BORDER_GREEN = "#22c55e"
FG_GREEN = "#86efac"

BG_YELLOW = "#713f12"
BORDER_YELLOW = "#eab308"
FG_YELLOW = "#fde047"

BG_RED = "#7f1d1d"
BORDER_RED = "#ef4444"
FG_RED = "#fca5a5"

BG_CUTOFF = "#4c0519"
BORDER_CUTOFF = "#f43f5e"
FG_CUTOFF = "#fda4af"

# --- Windows API Structures (GetLastInputInfo + SendInput) ---
PUL = ctypes.POINTER(ctypes.c_ulong)

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]

class INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", INPUT_UNION)]

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_MOVE = 0x0001

# Pool of distinct non-intrusive system signals to shuffle
SIGNAL_POOL = [
    ("VK_F13", "key", 0x7C),
    ("VK_F14", "key", 0x7D),
    ("VK_F15", "key", 0x7E),
    ("VK_F16", "key", 0x7F),
    ("VK_PAUSE", "key", 0x13),
    ("VK_LSHIFT", "key", 0xA0),
    ("MOUSE_0PX", "mouse", 0),
]


def get_idle_seconds() -> float:
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return max(0.0, millis / 1000.0)
    return 0.0


def _send_key_tap(vk: int):
    down = INPUT(
        type=INPUT_KEYBOARD,
        union=INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=None)),
    )
    up = INPUT(
        type=INPUT_KEYBOARD,
        union=INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)),
    )
    ctypes.windll.user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(down))
    ctypes.windll.user32.SendInput(1, ctypes.byref(up), ctypes.sizeof(up))


def _send_mouse_nudge():
    # 0-pixel relative move resets Windows idle timer without moving cursor
    inp = INPUT(
        type=INPUT_MOUSE,
        union=INPUT_UNION(
            mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_MOVE, time=0, dwExtraInfo=None)
        ),
    )
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


class Loggy3GuardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Loggy3Guard v2.1.0")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANS_KEY)
        self.root.wm_attributes("-transparentcolor", TRANS_KEY)
        self.root.geometry(f"{BADGE_SIZE}x{BADGE_SIZE}+24+24")

        # Keep-Awake & Shuffled Signal State
        self.keep_awake = False  # False = "K", True = "KA"
        self.last_signal_name = None
        self.next_pulse_interval = self._pick_random_interval()
        self.last_pulse_time = time.monotonic()

        # 02:30 AM EAT UTC-Boundary Cutoff State
        self.cutoff_locked = False
        self.cutoff_beeped_today = False
        self.last_cutoff_date = None

        # Fullscreen Stage State
        self.stage_win = None
        self.stage_label = None
        self.stage_state = None
        self.video_cap = None
        self._photo_ref = None

        # Circular Badge Canvas (Shows ONLY "K" or "KA")
        self.canvas = tk.Canvas(
            self.root,
            width=BADGE_SIZE,
            height=BADGE_SIZE,
            bg=TRANS_KEY,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack()

        pad = 3
        self.circle_id = self.canvas.create_oval(
            pad,
            pad,
            BADGE_SIZE - pad,
            BADGE_SIZE - pad,
            fill=BG_GREEN,
            outline=BORDER_GREEN,
            width=2.5,
        )
        self.text_id = self.canvas.create_text(
            BADGE_SIZE // 2,
            BADGE_SIZE // 2,
            text="K",
            font=("Consolas", 14, "bold"),
            fill=FG_GREEN,
        )

        # Drag & Click bindings
        self._drag_x = 0
        self._drag_y = 0
        self._moved = False
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", lambda e: self.toggle_stage())
        self.canvas.bind("<Button-3>", lambda e: self._quit())

        # Keyboard hotkeys when focused
        self.root.bind("<k>", lambda e: self.toggle_keep_awake())
        self.root.bind("<K>", lambda e: self.toggle_keep_awake())
        self.root.bind("<f>", lambda e: self.toggle_stage())
        self.root.bind("<F>", lambda e: self.toggle_stage())
        self.root.bind("<Escape>", lambda e: self._close_stage())

        self._tick()

    def _pick_random_interval(self) -> float:
        """Pick a fresh random delay strictly less than 2m 30s (150s)."""
        return round(random.uniform(MIN_PULSE_SEC, MAX_PULSE_SEC), 2)

    def _dispatch_shuffled_signal(self):
        """Shuffle signal pool and fire one distinct from the previous pulse."""
        candidates = [s for s in SIGNAL_POOL if s[0] != self.last_signal_name]
        random.shuffle(candidates)
        sig_name, sig_type, sig_code = random.choice(candidates)

        if sig_type == "key":
            _send_key_tap(sig_code)
        else:
            _send_mouse_nudge()

        self.last_signal_name = sig_name
        self.last_pulse_time = time.monotonic()
        self.next_pulse_interval = self._pick_random_interval()

    def _check_eat_cutoff(self) -> bool:
        """
        At 02:30 AM EAT (until 03:05 AM EAT):
        - Automatically shifts KA -> K (stops all signals)
        - Sounds a 4-tone descending beep alert to stop & upload before 03:00 AM EAT (00:00 UTC)
        """
        now_eat = datetime.now(EAT)
        today_key = now_eat.strftime("%Y-%m-%d")

        if now_eat.hour == 3 and now_eat.minute >= RESET_SAFE_MINUTE:
            if self.cutoff_locked or self.last_cutoff_date != today_key:
                self.cutoff_locked = False
                self.cutoff_beeped_today = False
                self.last_cutoff_date = today_key

        in_window = (
            (now_eat.hour == CUTOFF_HOUR and now_eat.minute >= CUTOFF_MINUTE)
            or (now_eat.hour == 3 and now_eat.minute < RESET_SAFE_MINUTE)
        )

        if in_window:
            self.cutoff_locked = True
            if self.keep_awake:
                self.keep_awake = False  # Shift KA -> K immediately
            if not self.cutoff_beeped_today:
                self.cutoff_beeped_today = True
                threading.Thread(target=self._play_cutoff_alarm, daemon=True).start()
            return True

        self.cutoff_locked = False
        return False

    @staticmethod
    def _play_cutoff_alarm():
        for freq in (1150, 900, 680, 900):
            winsound.Beep(freq, 220)
            time.sleep(0.06)

    @staticmethod
    def _play_red_beep():
        winsound.Beep(880, 140)

    def toggle_keep_awake(self):
        if self.cutoff_locked:
            threading.Thread(target=lambda: winsound.Beep(440, 180), daemon=True).start()
            return
        self.keep_awake = not self.keep_awake
        if self.keep_awake:
            self.last_pulse_time = time.monotonic()
            self.next_pulse_interval = self._pick_random_interval()

    # --- Drag / Click Handlers ---
    def _on_press(self, event):
        self._drag_x = event.x
        self._drag_y = event.y
        self._moved = False

    def _on_drag(self, event):
        if abs(event.x - self._drag_x) > 3 or abs(event.y - self._drag_y) > 3:
            self._moved = True
        x = self.root.winfo_x() + (event.x - self._drag_x)
        y = self.root.winfo_y() + (event.y - self._drag_y)
        self.root.geometry(f"+{x}+{y}")

    def _on_release(self, _event):
        if not self._moved:
            self.toggle_keep_awake()

    # --- Fullscreen Media Stage ($HOME\loggy_media: throne / car / dollars) ---
    def toggle_stage(self):
        if self.stage_win and tk.Toplevel.winfo_exists(self.stage_win):
            self._close_stage()
        else:
            self.stage_win = tk.Toplevel(self.root)
            self.stage_win.attributes("-fullscreen", True)
            self.stage_win.attributes("-topmost", True)
            self.stage_win.configure(bg="black")
            self.stage_label = tk.Label(self.stage_win, bg="black", fg="white", font=("Consolas", 18, "bold"))
            self.stage_label.pack(expand=True, fill="both")
            self.stage_win.bind("<Escape>", lambda e: self._close_stage())
            self.stage_win.bind("<k>", lambda e: self.toggle_keep_awake())
            self.stage_win.bind("<K>", lambda e: self.toggle_keep_awake())
            self.stage_state = None

    def _close_stage(self):
        if self.video_cap is not None:
            self.video_cap.release()
            self.video_cap = None
        if self.stage_win and tk.Toplevel.winfo_exists(self.stage_win):
            self.stage_win.destroy()
        self.stage_win = None
        self.stage_state = None

    def _find_media_file(self, stem: str):
        if not MEDIA_DIR.exists():
            return None
        for ext in (".mp4", ".webm", ".avi", ".gif", ".png", ".jpg", ".jpeg", ".webp"):
            p = MEDIA_DIR / f"{stem}{ext}"
            if p.exists():
                return p
        return None

    def _update_stage(self, zone: str):
        if not (self.stage_win and tk.Toplevel.winfo_exists(self.stage_win)):
            return
        stem_map = {"green": "throne", "yellow": "car", "red": "dollars", "cutoff": "dollars"}
        target_stem = stem_map.get(zone, "throne")

        if self.stage_state != target_stem:
            self.stage_state = target_stem
            if self.video_cap is not None:
                self.video_cap.release()
                self.video_cap = None
            media_path = self._find_media_file(target_stem)
            if media_path and HAS_MEDIA:
                if media_path.suffix.lower() in (".mp4", ".webm", ".avi"):
                    self.video_cap = cv2.VideoCapture(str(media_path))
                else:
                    img = Image.open(media_path)
                    sw = self.stage_win.winfo_screenwidth()
                    sh = self.stage_win.winfo_screenheight()
                    img = img.resize((sw, sh), Image.Resampling.LANCZOS)
                    self._photo_ref = ImageTk.PhotoImage(img)
                    self.stage_label.configure(image=self._photo_ref, text="")
            else:
                self.stage_label.configure(image="", text=f"LOGGY3GUARD [{target_stem.upper()}]")

        if self.video_cap is not None and HAS_MEDIA:
            ret, frame = self.video_cap.read()
            if not ret:
                self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.video_cap.read()
            if ret:
                sw = self.stage_win.winfo_screenwidth()
                sh = self.stage_win.winfo_screenheight()
                frame = cv2.cvtColor(cv2.resize(frame, (sw, sh)), cv2.COLOR_BGR2RGB)
                self._photo_ref = ImageTk.PhotoImage(Image.fromarray(frame))
                self.stage_label.configure(image=self._photo_ref)

    # --- Main 500ms Loop ---
    def _tick(self):
        in_cutoff = self._check_eat_cutoff()
        idle_sec = get_idle_seconds()

        if self.keep_awake and not in_cutoff:
            elapsed_since_pulse = time.monotonic() - self.last_pulse_time
            if elapsed_since_pulse >= self.next_pulse_interval or idle_sec >= (IDLE_LIMIT_SEC - 12):
                self._dispatch_shuffled_signal()
                idle_sec = get_idle_seconds()

        mode_tag = "KA" if self.keep_awake else "K"

        if in_cutoff:
            zone = "cutoff"
            bg, border, fg = BG_CUTOFF, BORDER_CUTOFF, FG_CUTOFF
        elif idle_sec >= RED_ZONE_SEC:
            zone = "red"
            bg, border, fg = BG_RED, BORDER_RED, FG_RED
            threading.Thread(target=self._play_red_beep, daemon=True).start()
        elif idle_sec >= YELLOW_ZONE_SEC:
            zone = "yellow"
            bg, border, fg = BG_YELLOW, BORDER_YELLOW, FG_YELLOW
        else:
            zone = "green"
            bg, border, fg = BG_GREEN, BORDER_GREEN, FG_GREEN

        self.canvas.itemconfigure(self.circle_id, fill=bg, outline=border)
        self.canvas.itemconfigure(self.text_id, text=mode_tag, fill=fg)
        self._update_stage(zone)
        self.root.after(500, self._tick)

    def _quit(self):
        self._close_stage()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = Loggy3GuardApp(root)
    root.mainloop()