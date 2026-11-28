# Loggy3 Guard v2.0.0

A lightweight Windows desktop idle watchdog built to keep your **Loggy3** session active and prevent accidental 3-minute idle cutoffs.

- [Download Loggy3Guard.exe (Latest Release)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.exe)
- [Download Loggy3Guard.zip (Latest Release)](https://github.com/Pantane1/loggy3-guard/releases/latest/download/Loggy3Guard.zip)

## What's New in v2.0.0
- **Traffic-Light Color Flow:** Green (Active) -> Yellow (Idle) -> Red (30s Warning).
- **Keep-Awake Auto-Reset ([KA]):** Enabled by default (press K to toggle) - sends a harmless VK_F15 + 1px micro-nudge at 00:30 remaining to roll the timer back to 03:00.

## Controls
- **Move Mini Pill:** Left-click and drag anywhere on screen.
- **Toggle Keep-Awake ([KA]):** Click the widget and press K (ON by default).
- **Toggle Full-Screen Mode:** Double-click the widget or press F.
- **Exit Full-Screen Mode:** Double-click anywhere on screen or press Esc.
- **Quit App:** Right-click the widget anytime.

## Run From Source
    git clone https://github.com/Pantane1/loggy3-guard.git
    cd loggy3-guard
    python -m pip install -r requirements.txt
    python loggy_guard.py

Built by [Pantane](https://pantane.is-a.dev)
