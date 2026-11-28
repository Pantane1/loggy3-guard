<div align="center">

# 🛡️ Loggy3 Guard

**A lightweight Windows desktop idle watchdog that keeps your Loggy3 session active and prevents accidental 3-minute idle cutoffs.**

[![Version](https://img.shields.io/badge/Version-v2.0.0-16A34A?style=for-the-badge)](https://github.com/Pantane1/loggy3-guard/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows_10%2F11-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Pantane1/loggy3-guard/releases/latest)
[![Python](https://img.shields.io/badge/Built_With-Python-FACC15?style=for-the-badge&logo=python&logoColor=111111)](https://github.com/Pantane1/loggy3-guard)

[![Download Loggy3Guard.exe](https://img.shields.io/badge/Download-Loggy3Guard.exe-16A34A?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.exe)
[![Download Loggy3Guard.zip](https://img.shields.io/badge/Download-Loggy3Guard.zip-FACC15?style=for-the-badge&logoColor=111111)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.zip)

</div>

---

## ✨ Features

* **Traffic-Light Status Progression:** Shifts smoothly from **Green** (Active) to **Yellow** (Idle countdown) to **Red** (30-second warning) across Loggy3's `180s` idle window.
* **Keep-Awake Auto-Rollback (`[KA]`):** Enabled by default (`K` to toggle)—fires a harmless `VK_F15` tap and a `1px` micro-nudge at `00:30` remaining so your timer resets cleanly to `03:00`.
* **Dual Display Modes:** Switch between a borderless, draggable always-on-top mini pill and a full-screen visual stage with a live HUD timer.
* **Zero Keylogging:** Reads Windows' native `GetLastInputInfo` idle timestamp directly from `user32.dll` without recording keystrokes.
* **Standalone Windows Executable:** Runs out of the box on Windows with zero Python installation or dependencies required.

---

## 🚦 Visual States

| State | Idle Window | Mini Pill | Full-Screen Stage |
| :--- | :--- | :--- | :--- |
| 🟢 **Active** | `00:00` – `00:01.5` | Green status pill (`03:00`) | Boss on the Throne visual |
| 🟡 **Idle** | `00:01.5` – `02:30` | Yellow countdown pill | Speeding sports car animation |
| 🔴 **Warning** | `02:30` – `03:00` | Flashing red alert pill | Flashing red border, audio beep, and flying dollars animation *(when `[KA]` is off)* |

---

## 🚀 Quick Start (No Python Required)

1. Download **`Loggy3Guard.exe`** (or extract **`Loggy3Guard.zip`**) from the [Latest Release](https://github.com/Pantane1/loggy3-guard/releases/latest).
2. Double-click `Loggy3Guard.exe` to launch.
   > **Note:** If Windows SmartScreen displays a prompt on first launch, click **More info → Run anyway**.

---

## 🎮 Controls

| Action | Shortcut / Gesture |
| :--- | :--- |
| **Move Mini Pill** | Left-click and drag anywhere on screen |
| **Toggle Keep-Awake (`[KA]`)** | Click widget and press `K` *(ON by default)* |
| **Toggle Full-Screen Mode** | Double-click widget or press `F` |
| **Exit Full-Screen Mode** | Double-click anywhere on screen or press `Esc` |
| **Close Application** | Right-click widget anytime |

---

## 🛠️ Run From Source

```powershell
git clone [https://github.com/Pantane1/loggy3-guard.git](https://github.com/Pantane1/loggy3-guard.git)
cd loggy3-guard
python -m pip install -r requirements.txt
python loggy_guard.py

```

### Customizing Full-Screen Visuals

Drop your own files into `loggy_media/` using the same filenames to swap out the full-screen stage visuals:

* `throne.png` — Displayed during the **Active** state.
* `car.gif` — Loops during the **Idle** countdown.
* `dollars.gif` — Loops during the **30-second Red Warning** state.

---

## 👤 Author

Built by **[Pantane 🌵](https://pantane.is-a.dev)**
