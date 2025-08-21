from flask import Flask, Response, render_template, jsonify
import time
import random
import threading
import platform
import subprocess
import re
from collections import deque

app = Flask(__name__)

# --- Configuration ---
UPDATE_INTERVAL_SEC = 0.10  # how often to emit a new sample
WINDOW_SEC = 15             # recommended graph window length on the frontend
SIM_MIN, SIM_MAX = 20, 95   # simulated signal strength bounds (percent)

def try_read_signal_percent():
    """
    Attempt to read real Wi‑Fi signal strength as a percentage via common OS commands.
    Returns an int 0..100 if successful, otherwise None.
    """
    system = platform.system()

    try:
        if system == "Windows":
            # Parse: netsh wlan show interfaces | find "Signal"
            out = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"], stderr=subprocess.STDOUT, text=True, encoding="utf-8"
            )
            # Look for a line like: "Signal                   : 92%"
            m = re.search(r"Signal\s*:\s*(\d+)\s*%", out)
            if m:
                return int(m.group(1))

        elif system == "Linux":
            # Try nmcli if available (more consistent than iwconfig)
            try:
                out = subprocess.check_output(
                    ["nmcli", "-t", "-f", "IN-USE,SIGNAL", "dev", "wifi"],
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8"
                )
                # Lines like: "*:72" or ":54" -> when connected the line starts with '*'
                # Prefer the connected one if present
                lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
                connected = [ln for ln in lines if ln.startswith("*:")]
                target = connected[0] if connected else (lines[0] if lines else None)
                if target and ":" in target:
                    sig = target.split(":")[1]
                    return int(sig)
            except (FileNotFoundError, subprocess.CalledProcessError):
                # Fallback to iwconfig
                out = subprocess.check_output(["iwconfig"], stderr=subprocess.STDOUT, text=True, encoding="utf-8")
                # Look for Link Quality=x/y  or Signal level=-40 dBm
                m = re.search(r"Link Quality=(\d+)\s*/\s*(\d+)", out)
                if m:
                    cur, maxv = int(m.group(1)), int(m.group(2))
                    if maxv > 0:
                        return int(round(cur * 100 / maxv))
                m2 = re.search(r"Signal level=([-+]?\d+)\s*dBm", out)
                if m2:
                    dbm = int(m2.group(1))
                    # Map typical [-100..-30] dBm to [0..100]%
                    pct = int(round( max(0, min(100, (dbm + 100) * (100/70))) ))
                    return pct

        elif system == "Darwin":  # macOS
            # airport -I gives agrCtlRSSI in dBm
            try:
                out = subprocess.check_output(
                    ["/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport", "-I"],
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8"
                )
                m = re.search(r"agrCtlRSSI:\s*(-?\d+)", out)
                if m:
                    dbm = int(m.group(1))
                    pct = int(round( max(0, min(100, (dbm + 100) * (100/70))) ))
                    return pct
            except (FileNotFoundError, subprocess.CalledProcessError):
                pass
    except Exception:
        # Swallow and fall back to simulation
        pass

    return None

# Simple stateful random-walk simulator for signal %
class SignalSimulator:
    def __init__(self, lo=SIM_MIN, hi=SIM_MAX):
        self.lo, self.hi = lo, hi
        self.value = random.randint(lo+5, hi-5)

    def step(self):
        # small random walk with gentle noise, clamp to bounds
        drift = random.uniform(-2.0, 2.0)
        noise = random.uniform(-0.8, 0.8)
        self.value = max(self.lo, min(self.hi, self.value + drift + noise))
        return int(round(self.value))

sim = SignalSimulator()

def signal_generator():
    """
    Server-Sent Events (SSE) stream that yields JSON with:
      { "value": <0..100>, "mode": "real"|"simulated", "ts": <epoch_ms> }
    """
    while True:
        real = try_read_signal_percent()
        if real is None:
            val = sim.step()
            mode = "simulated"
        else:
            val = real
            mode = "real"

        payload = f'data: {{"value": {val}, "mode": "{mode}", "ts": {int(time.time()*1000)} }}\n\n'
        yield payload
        time.sleep(UPDATE_INTERVAL_SEC)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/stream")
def stream():
    return Response(signal_generator(), mimetype="text/event-stream")

@app.route("/health")
def health():
    return jsonify({"status": "ok", "update_interval_sec": UPDATE_INTERVAL_SEC})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
