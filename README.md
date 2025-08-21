# Wi‑Fi Signal Oscilloscope (Flask + HTML/CSS/JS)

A tiny web app that visualises Wi‑Fi signal strength like an oscilloscope: black background, neon‑green trace.

## Features
- Clean, dark UI with subtle grid—green signal line on black background.
- Real‑time rendering on a `<canvas>` via Server‑Sent Events (SSE).
- Attempts to read **real Wi‑Fi strength** (%), with graceful fallback to a **simulated** signal.
- Controls for **Start/Stop**, **Sensitivity**, and **Sweep window** (graph width in seconds).

## How it works
- Backend: Flask exposes `/stream` which emits a JSON event ~every 100 ms.
  - It tries to read real Wi‑Fi signal:
    - **Windows**: `netsh wlan show interfaces` → parse `Signal : 92%`
    - **Linux**: `nmcli -t -f IN-USE,SIGNAL dev wifi` (preferred) or `iwconfig`
    - **macOS**: `airport -I` → parse `agrCtlRSSI` (dBm mapped to %)
  - If unavailable, it falls back to a smooth random‑walk **simulator** (20–95%).
- Frontend: HTML/CSS/JS
  - Canvas draws a scrolling, oscilloscope‑style green line on a black background.
  - Status badge shows **REAL / SIMULATED**.

## Quickstart
```bash
# 1) Create & activate a virtual env (optional, recommended)
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2) Install deps
pip install -r requirements.txt

# 3) Run
python app.py
# Open http://localhost:5000
```

> Note: Real signal detection depends on your OS and available CLI tools. If not found, you'll see **SIMULATED** in the header.

## Files
```
wifi-oscilloscope-app/
├─ app.py                # Flask backend + SSE
├─ requirements.txt
├─ templates/
│  └─ index.html         # UI
├─ static/
│  ├─ styles.css         # Clean dark theme
│  └─ app.js             # Canvas renderer + SSE client
└─ README.md
```

## Config
You can tweak these constants in `app.py`:
- `UPDATE_INTERVAL_SEC` – emission cadence (default 0.10 s)
- `WINDOW_SEC` – suggested default sweep window (front‑end has its own control)
- `SIM_MIN`, `SIM_MAX` – simulator bounds

## Troubleshooting
- **Disconnected / no graph**: Check backend logs; visit `/health` to confirm alive.
- **Linux without `nmcli`**: The code falls back to `iwconfig`. Install `network-manager` to get `nmcli` if desired.
- **macOS “airport not found”**: Ensure you used the full path included in the code.
- **Behind a proxy**: SSE is a simple HTTP stream; most setups work out‑of‑the‑box.

Enjoy!
