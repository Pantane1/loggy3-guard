# 🛡️ Loggy3 Guard

A lightweight Windows desktop idle watchdog built to keep your **Loggy3** session active and prevent accidental 3-minute idle cutoffs.

[![Download Latest Release](https://img.shields.io/badge/Download-Loggy3Guard.exe-FACC15?style=for-the-badge&logo=windows&logoColor=111111)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.exe)
[![Download ZIP](https://img.shields.io/badge/Download-Loggy3Guard.zip-F97316?style=for-the-badge)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.zip)

---

## ✨ How It Works

Loggy3 Guard monitors system-wide keyboard and mouse activity natively through the Windows `GetLastInputInfo` API (zero keylogging or background tracking) and shifts through three visual states as your 3-minute (`180s`) idle window runs down:

| State | Idle Window | Visual & Audio Alert |
| :--- | :--- | :--- |
| 🟡 **Active** | `00:00` – `00:01.5` | Yellow status pill / Boss on the Throne visual |
| 🟠 **Idle** | `00:01.5` – `02:30` | Orange countdown pill / Speeding car animation |
| 🔴 **Warning** | `02:30` – `03:00` | Flashing red alert border, audible beep, and flying dollars animation (30s before cutoff) |

---

## 🚀 Quick Start (No Python Required)

1. Download **`Loggy3Guard.exe`** (or extract **`Loggy3Guard.zip`**) from the [Latest Release](https://github.com/Pantane1/loggy3-guard/releases/latest).
2. Double-click `Loggy3Guard.exe` to launch.
   > *Note: If Windows SmartScreen displays a prompt on first launch, click **More info → Run anyway**.*

---

## 🎮 Controls

* **Move Mini Pill:** Left-click and drag anywhere on screen.
* **Toggle Full-Screen Mode:** Double-click the widget or press `F`.
* **Exit Full-Screen Mode:** Double-click anywhere on screen or press `Esc`.
* **Quit App:** Right-click the widget anytime.

---

## 🛠️ Run From Source (Developers)

If you want to customize the timers or swap in your own visuals:

```powershell
git clone [https://github.com/Pantane1/loggy3-guard.git](https://github.com/Pantane1/loggy3-guard.git)
cd loggy3-guard
python -m pip install -r requirements.txt
python loggy_guard.py

```

### Customizing Full-Screen Visuals

Replace any of the files inside the `loggy_media/` folder while keeping the same filenames:

* `throne.png` — Shown during the **Active** state.
* `car.gif` — Loops during the **Idle** countdown.
* `dollars.gif` — Loops during the **30-second Red Warning** state.

---

## 👤 Author

Built by **[Pantane](https://pantane.is-a.dev)**
