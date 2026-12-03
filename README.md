<div align="center">

# 🛡️ Loggy3 Guard

A lightweight Windows desktop idle watchdog that keeps your Loggy3 session active and prevents accidental 3-minute idle cutoffs.

![Version](https://img.shields.io/badge/VERSION-V2.1.0-86efac?style=for-the-badge&logo=github&labelColor=14532d)
![Platform](https://img.shields.io/badge/PLATFORM-WINDOWS_10/11-3b82f6?style=for-the-badge&logo=windows&labelColor=1e3a8a)
![Built With](https://img.shields.io/badge/BUILT_WITH-PYTHON-fde047?style=for-the-badge&logo=python&labelColor=713f12)

---

## What's New in v2.1.0
* **Minimal Round Badge UI:** A clean, circular status badge showing only `K` or `KA` while silently tracking your idle states (Green, Yellow, Red) without cluttered text timers.
* **Randomized Sub-150s Signals:** Every keep-awake cycle picks a fresh random delay between `35s` and `142s` (strictly below Loggy3's `2m 30s` deadline) so your patterns never repeat.
* **Shuffled Polymorphic Inputs:** Alternates and rotates non-intrusive system inputs (`VK_F13`–`VK_F16`, `VK_PAUSE`, `VK_LSHIFT` taps, or `0px` mouse nudges) to avoid fixed keystroke telemetry.
* **Automatic 02:30 AM EAT Cutoff:** Shifts `KA` to `K` and sounds a 4-tone alarm at `02:30 AM EAT` so you stop and upload cleanly before the `03:00 AM EAT` (`00:00 UTC`) daily reset. Unlocks safely at `03:05 AM EAT`.

---

## 🎮 Controls

* **Left-Click / Press `K`**: Toggle Keep-Awake (`K` ↔ `KA`)
* **Click & Drag**: Drag the circular status badge anywhere on your screen
* **Double-Click / Press `F`**: Open fullscreen visual stage (`$HOME/loggy_media`)
* **Right-Click**: Close Loggy3 Guard

---

## 🛠️ Installation & Setup

1. Go to the **Releases** page and download `Loggy3Guard-v2.1.0.zip`.
2. Extract the file and run `Loggy3Guard.exe` (if Windows Defender pops up, click "More Info" -> "Run anyway").
3. (Optional) Custom media for your stage goes in `C:\Users\<YourUsername>\loggy_media` as `throne`, `car`, and `dollars` (`.mp4`, `.png`, `.jpg`, etc.).
---

## 👤 Author

Built by **[Pantane 🌵](https://pantane.is-a.dev)**
