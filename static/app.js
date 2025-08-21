// Canvas-based oscilloscope style renderer with SSE input
const canvas = document.getElementById("scope");
const ctx = canvas.getContext("2d");
const valueNowEl = document.getElementById("valueNow");
const modeBadge = document.getElementById("modeBadge");
const btnStart = document.getElementById("btnStart");
const btnStop = document.getElementById("btnStop");
const sensitivity = document.getElementById("sensitivity");
const windowSec = document.getElementById("windowSec");

let running = true;
let buffer = []; // {ts, value}
let maxPoints = 150; // dynamically adjusted based on sweep/window
let source = null;

// Resize canvas to device pixels for crisp lines
function resizeCanvas() {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = canvas.clientWidth * dpr;
  canvas.height = canvas.clientHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
window.addEventListener("resize", resizeCanvas);
resizeCanvas();

function startStream() {
  if (source) return;
  source = new EventSource("/stream");
  source.onmessage = (evt) => {
    const data = JSON.parse(evt.data);
    if (!running) return;

    // Maintain a moving window in seconds
    const now = Date.now();
    buffer.push({ ts: data.ts || now, value: data.value });
    const winMs = parseInt(windowSec.value, 10) * 1000;
    const cutoff = now - winMs;
    buffer = buffer.filter(p => p.ts >= cutoff);

    const pct = Math.max(0, Math.min(100, data.value));
    valueNowEl.textContent = `${pct}%`;
    modeBadge.textContent = data.mode === "real" ? "REAL" : "SIMULATED";
    draw();
  };
  source.onerror = () => {
    modeBadge.textContent = "DISCONNECTED";
  };
}

function stopStream() {
  if (source) {
    source.close();
    source = null;
  }
}

btnStart.addEventListener("click", () => {
  running = true;
  startStream();
});
btnStop.addEventListener("click", () => {
  running = false;
  stopStream();
});

// Main draw function
function draw() {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;

  // Clear to black
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, w, h);

  if (buffer.length < 2) return;

  // Determine x spacing by time window
  const winMs = parseInt(windowSec.value, 10) * 1000;
  const now = Date.now();
  const scaleX = (xTs) => {
    const t = (xTs - (now - winMs)) / winMs;
    return t * w;
  };

  // Convert 0..100% to vertical position with sensitivity
  const sens = parseFloat(sensitivity.value);
  const scaleY = (pct) => {
    // Apply slight easing/sensitivity for flair
    const eased = Math.pow(pct / 100, sens);
    // 0% at bottom, 100% at top
    return h - eased * h;
  };

  // Glow effect
  ctx.shadowColor = "rgba(0, 255, 100, 0.6)";
  ctx.shadowBlur = 8;
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#00ff66";
  ctx.beginPath();
  for (let i = 0; i < buffer.length; i++) {
    const x = scaleX(buffer[i].ts);
    const y = scaleY(buffer[i].value);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  // Small dot at the latest point
  const last = buffer[buffer.length - 1];
  const lx = scaleX(last.ts);
  const ly = scaleY(last.value);
  ctx.fillStyle = "#00ff66";
  ctx.shadowBlur = 14;
  ctx.beginPath();
  ctx.arc(lx, ly, 3, 0, Math.PI * 2);
  ctx.fill();
}

// Kick things off
startStream();
draw();
