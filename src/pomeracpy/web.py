def render_html(width: int, height: int, read_only: bool = False, has_backlight: bool = True) -> str:
    ro_flag = "true" if read_only else "false"
    bl_style = "" if has_backlight else "display:none"
    input_style = "display:none" if read_only else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='2' y='5' width='28' height='22' rx='4' fill='%231c1e24' stroke='%23e5a93c' stroke-width='2'/%3E%3Crect x='6' y='9' width='20' height='11' rx='1.5' fill='%23090a0d'/%3E%3Ccircle cx='24' cy='23.5' r='1.5' fill='%234cc38a'/%3E%3C/svg%3E">
<title>pomeracpy · {width}x{height}</title>
<style>
  :root {{
    --bg: #0e0f12;
    --bg-glow: #181a20;
    --chassis-top: #23252a;
    --chassis-bottom: #17181c;
    --chassis-edge: rgba(255, 255, 255, 0.08);
    --chassis-shadow: rgba(0, 0, 0, 0.72);
    --surface: #1a1c21;
    --surface-hover: #252830;
    --border: rgba(255, 255, 255, 0.09);
    --text: #e6e8ee;
    --muted: #8b909e;
    --accent: #e5a93c;
    --accent-soft: rgba(229, 169, 60, 0.18);
    --live: #4cc38a;
    --danger: #e55353;
    --radius-chassis: 16px;
    --radius-key: 7px;
    --font-ui: -apple-system, BlinkMacSystemFont, "Inter", "Helvetica Neue", sans-serif;
    --font-mono: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, monospace;
  }}

  * {{ box-sizing: border-box; }}

  html, body {{
    margin: 0;
    height: 100%;
    background:
      radial-gradient(ellipse 80% 55% at 50% 0%, var(--bg-glow) 0%, var(--bg) 72%);
    color: var(--text);
    font-family: var(--font-ui);
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }}

  .viewport {{
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 20px 24px 18px;
    gap: 16px;
    outline: none;
  }}

  .chassis {{
    position: relative;
    display: flex;
    flex-direction: column;
    background: linear-gradient(180deg, var(--chassis-top) 0%, var(--chassis-bottom) 100%);
    border-radius: var(--radius-chassis);
    padding: 14px 14px 12px;
    border: 1px solid var(--chassis-edge);
    box-shadow:
      0 28px 70px var(--chassis-shadow),
      0 2px 6px rgba(0, 0, 0, 0.45),
      inset 0 1px 0 rgba(255, 255, 255, 0.12),
      inset 0 -1px 0 rgba(0, 0, 0, 0.55);
    transition: box-shadow 180ms ease, border-color 180ms ease;
    max-width: 100%;
    max-height: calc(100vh - 96px);
  }}

  .chassis.active {{
    border-color: rgba(229, 169, 60, 0.42);
    box-shadow:
      0 30px 76px var(--chassis-shadow),
      0 0 0 1px rgba(229, 169, 60, 0.22),
      inset 0 1px 0 rgba(255, 255, 255, 0.14);
  }}

  .screen-well {{
    position: relative;
    background: #050506;
    border-radius: 7px;
    padding: 3px;
    box-shadow:
      inset 0 2px 6px rgba(0, 0, 0, 0.9),
      0 1px 0 rgba(255, 255, 255, 0.06);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  #screen {{
    display: block;
    max-width: calc(100vw - 84px);
    max-height: calc(100vh - 168px);
    width: auto;
    height: auto;
    border-radius: 4px;
    image-rendering: crisp-edges;
    user-select: none;
    -webkit-user-drag: none;
  }}

  .chin {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 6px 0;
    gap: 16px;
    font-size: 13px;
    line-height: 1;
  }}

  .wordmark {{
    display: flex;
    align-items: center;
    gap: 10px;
    letter-spacing: 0.04em;
    font-weight: 600;
    color: rgba(230, 232, 238, 0.72);
    user-select: none;
  }}

  .wordmark-sub {{
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 500;
    color: var(--muted);
    letter-spacing: 0;
    font-variant-numeric: tabular-nums;
  }}

  .indicators {{
    display: flex;
    align-items: center;
    gap: 14px;
    font-size: 12px;
    color: var(--muted);
    user-select: none;
  }}

  .led-group {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}

  .led {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #3a3d46;
    transition: background-color 120ms ease, box-shadow 120ms ease;
  }}

  .led.live {{
    background: var(--live);
    box-shadow: 0 0 8px rgba(76, 195, 138, 0.7);
  }}

  .led.offline {{
    background: var(--danger);
    box-shadow: 0 0 8px rgba(229, 83, 83, 0.65);
  }}

  .led.kbd {{
    background: var(--accent);
    box-shadow: 0 0 9px rgba(229, 169, 60, 0.85);
  }}

  .led.tx {{
    background: #e6e8ee;
    box-shadow: 0 0 7px rgba(230, 232, 238, 0.85);
  }}

  .dock {{
    display: flex;
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 6px 8px;
    background: rgba(26, 28, 33, 0.86);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.42);
    transition: opacity 180ms ease, transform 180ms ease;
  }}

  .dock.hidden {{
    opacity: 0;
    pointer-events: none;
    transform: translateY(10px);
  }}

  .sep {{
    width: 1px;
    height: 18px;
    background: var(--border);
    margin: 0 3px;
  }}

  .key {{
    appearance: none;
    background: linear-gradient(180deg, #272a32 0%, #1e2027 100%);
    color: var(--text);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-bottom-color: rgba(0, 0, 0, 0.65);
    border-radius: var(--radius-key);
    padding: 6px 11px;
    font-family: var(--font-ui);
    font-size: 13px;
    font-weight: 500;
    line-height: 1.1;
    cursor: pointer;
    box-shadow:
      0 2px 0 rgba(0, 0, 0, 0.5),
      inset 0 1px 0 rgba(255, 255, 255, 0.08);
    transition: background 120ms ease, border-color 120ms ease, transform 60ms ease, box-shadow 60ms ease;
  }}

  .key:hover {{
    background: linear-gradient(180deg, #30343e 0%, #242730 100%);
    border-color: rgba(255, 255, 255, 0.18);
  }}

  .key:active {{
    transform: translateY(1px);
    box-shadow: 0 1px 0 rgba(0, 0, 0, 0.5);
  }}

  .key.accent {{
    background: linear-gradient(180deg, #ecb64e 0%, #d4962a 100%);
    color: #14120c;
    border-color: rgba(255, 224, 150, 0.5);
    border-bottom-color: rgba(112, 74, 12, 0.8);
    font-weight: 600;
  }}

  .key.accent:hover {{
    background: linear-gradient(180deg, #f3c160 0%, #dfa133 100%);
  }}

  .toast {{
    position: fixed;
    top: 18px;
    left: 50%;
    transform: translateX(-50%) translateY(-8px);
    background: rgba(26, 28, 33, 0.94);
    color: var(--text);
    border: 1px solid rgba(229, 169, 60, 0.35);
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 13px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 160ms ease, transform 160ms ease;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.5);
  }}

  .toast.show {{
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }}

  dialog {{
    background: #1a1c21;
    color: var(--text);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
    padding: 18px;
    width: min(540px, 92vw);
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.75);
  }}

  dialog::backdrop {{
    background: rgba(8, 9, 12, 0.72);
    backdrop-filter: blur(4px);
  }}

  .dlg-title {{
    font-size: 15px;
    font-weight: 600;
    margin-bottom: 4px;
  }}

  .dlg-sub {{
    font-size: 13px;
    color: var(--muted);
    margin-bottom: 12px;
  }}

  textarea {{
    width: 100%;
    min-height: 120px;
    background: #111216;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
    font-family: var(--font-mono);
    font-size: 13px;
    line-height: 1.5;
    resize: vertical;
    outline: none;
  }}

  textarea:focus {{
    border-color: rgba(229, 169, 60, 0.6);
  }}

  .dlg-actions {{
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 12px;
  }}

  body.zen .viewport {{
    padding: 10px;
  }}

  body.zen .chassis {{
    max-height: calc(100vh - 20px);
  }}

  body.zen #screen {{
    max-height: calc(100vh - 82px);
    max-width: calc(100vw - 48px);
  }}
</style>
</head>
<body>
<div class="toast" id="toast"></div>
<main class="viewport" id="stage" tabindex="0">
  <section class="chassis" id="chassis">
    <div class="screen-well">
      <img id="screen" src="/stream" alt="Linux framebuffer stream">
    </div>
    <div class="chin">
      <div class="wordmark">
        <span>pomeracpy</span>
        <span class="wordmark-sub">{width}×{height}</span>
      </div>
      <div class="indicators">
        <span class="led-group"><span class="led live" id="ledLive"></span><span id="liveLabel">Live</span></span>
        <span class="led-group"><span class="led" id="ledKbd"></span><span id="kbdLabel">Click to type</span></span>
        <span class="led-group" title="Key transmit activity"><span class="led" id="ledTx"></span><span>TX</span></span>
      </div>
    </div>
  </section>

  <nav class="dock" id="dock" aria-label="Device controls">
    <button class="key" style="{input_style}" onclick="tap('ZenkakuHankaku')" title="Toggle Japanese IME">IME</button>
    <button class="key" style="{input_style}" onclick="tap('Escape')">Esc</button>
    <button class="key" style="{input_style}" onclick="combo('ControlLeft','KeyC')">Ctrl+C</button>
    <button class="key" style="{input_style}" onclick="combo('ControlLeft','KeyD')">Ctrl+D</button>
    <button class="key" style="{input_style}" onclick="openPaste()">Paste</button>
    <span class="sep" style="{bl_style}"></span>
    <button class="key" style="{bl_style}" onclick="act('bright_down')">Bri −</button>
    <button class="key" style="{bl_style}" onclick="act('bright_up')">Bri +</button>
    <span class="sep"></span>
    <button class="key" onclick="saveShot()">Shot</button>
    <button class="key" onclick="toggleZen()" id="zenBtn">Zen</button>
    <button class="key accent" onclick="toggleFull()">Full</button>
  </nav>
</main>

<dialog id="pasteDlg">
  <div class="dlg-title">Paste ASCII text</div>
  <div class="dlg-sub">Typed into the device through uinput. Press Cmd+Enter to send.</div>
  <textarea id="pasteBox" placeholder="Command, URL, or path..."></textarea>
  <div class="dlg-actions">
    <button class="key" onclick="closePaste()">Cancel</button>
    <button class="key accent" onclick="submitPaste()">Send</button>
  </div>
</dialog>

<script>
const READ_ONLY = {ro_flag};
if (window.location.search.includes("token=")) {{
  const url = new URL(window.location.href);
  url.searchParams.delete("token");
  const qs = url.searchParams.toString();
  window.history.replaceState(null, "", url.pathname + (qs ? "?" + qs : "") + url.hash);
}}
const stage = document.getElementById("stage");
const chassis = document.getElementById("chassis");
const screenImg = document.getElementById("screen");
const dock = document.getElementById("dock");
const ledLive = document.getElementById("ledLive");
const liveLabel = document.getElementById("liveLabel");
const ledKbd = document.getElementById("ledKbd");
const kbdLabel = document.getElementById("kbdLabel");
const ledTx = document.getElementById("ledTx");
const toastEl = document.getElementById("toast");
const pasteDlg = document.getElementById("pasteDlg");
const pasteBox = document.getElementById("pasteBox");
const pressed = new Set();
let txTimer = null;
let toastTimer = null;
let retryTimer = null;

function notify(msg) {{
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("show"), 1500);
}}

function blinkTx() {{
  ledTx.classList.add("tx");
  clearTimeout(txTimer);
  txTimer = setTimeout(() => ledTx.classList.remove("tx"), 70);
}}

function sendKey(code, down) {{
  if (READ_ONLY) return;
  if (down) blinkTx();
  fetch("/key", {{
    method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{code, down}}),
    keepalive: true
  }}).catch(() => {{}});
}}

function tap(code) {{
  sendKey(code, true);
  setTimeout(() => sendKey(code, false), 35);
  stage.focus();
}}

function combo(mod, key) {{
  sendKey(mod, true);
  setTimeout(() => sendKey(key, true), 20);
  setTimeout(() => sendKey(key, false), 55);
  setTimeout(() => sendKey(mod, false), 75);
  stage.focus();
}}

function act(name) {{
  fetch("/action", {{
    method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{action: name}})
  }}).then(() => {{
    notify(name === "bright_up" ? "Brightness up" : "Brightness down");
  }}).catch(() => {{}});
  stage.focus();
}}

function openPaste() {{
  if (READ_ONLY) return;
  pasteBox.value = "";
  pasteDlg.showModal();
  pasteBox.focus();
}}

function closePaste() {{
  pasteDlg.close();
  stage.focus();
}}

function submitPaste() {{
  const text = pasteBox.value;
  if (text) {{
    blinkTx();
    fetch("/paste", {{
      method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{text}})
    }}).then(() => notify("Sent " + text.length + " chars")).catch(() => {{}});
  }}
  closePaste();
}}

function saveShot() {{
  const a = document.createElement("a");
  a.href = "/frame.jpg?t=" + Date.now();
  a.download = "pomera-" + new Date().toISOString().replace(/[:.]/g, "-") + ".jpg";
  a.click();
  notify("Saved screenshot");
  stage.focus();
}}

function toggleZen() {{
  const on = document.body.classList.toggle("zen");
  dock.classList.toggle("hidden", on);
  if (on) notify("Zen mode (double-click bezel to show dock)");
  stage.focus();
}}

function toggleFull() {{
  if (!document.fullscreenElement) document.documentElement.requestFullscreen();
  else document.exitFullscreen();
  stage.focus();
}}

function setActive(on) {{
  chassis.classList.toggle("active", on && !READ_ONLY);
  ledKbd.classList.toggle("kbd", on && !READ_ONLY);
  if (READ_ONLY) {{
    kbdLabel.textContent = "Read-only";
  }} else {{
    kbdLabel.textContent = on ? "Keyboard linked" : "Click to type";
  }}
}}

function reconnectStream() {{
  ledLive.classList.remove("live");
  ledLive.classList.add("offline");
  liveLabel.textContent = "Reconnecting";
  clearTimeout(retryTimer);
  retryTimer = setTimeout(() => {{
    screenImg.src = "/stream?t=" + Date.now();
  }}, 1500);
}}

screenImg.addEventListener("load", () => {{
  ledLive.classList.remove("offline");
  ledLive.classList.add("live");
  liveLabel.textContent = "Live";
}});
screenImg.addEventListener("error", reconnectStream);

chassis.addEventListener("dblclick", () => {{
  if (document.body.classList.contains("zen")) toggleZen();
}});

pasteBox.addEventListener("keydown", (e) => {{
  if ((e.metaKey || e.ctrlKey) && e.code === "Enter") {{
    e.preventDefault();
    submitPaste();
  }}
}});

stage.addEventListener("focus", () => setActive(true));
stage.addEventListener("blur", () => {{
  for (const c of pressed) sendKey(c, false);
  pressed.clear();
  setActive(false);
}});
stage.addEventListener("click", () => stage.focus());

stage.addEventListener("keydown", (e) => {{
  if (READ_ONLY || pasteDlg.open) return;
  if (e.metaKey && e.code === "KeyV") {{
    e.preventDefault();
    if (navigator.clipboard && navigator.clipboard.readText) {{
      navigator.clipboard.readText().then((text) => {{
        if (text) {{
          blinkTx();
          fetch("/paste", {{
            method: "POST",
            headers: {{"Content-Type": "application/json"}},
            body: JSON.stringify({{text}})
          }}).then(() => notify("Pasted " + text.length + " chars")).catch(() => {{}});
        }}
      }}).catch(() => openPaste());
    }} else {{
      openPaste();
    }}
    return;
  }}
  if (e.metaKey && (e.code === "KeyR" || e.code === "KeyW" || e.code === "KeyT" || e.code === "KeyL")) return;
  e.preventDefault();
  e.stopPropagation();
  const code = e.code === "CapsLock" ? "ZenkakuHankaku" : e.code;
  pressed.add(code);
  sendKey(code, true);
}});

stage.addEventListener("keyup", (e) => {{
  if (READ_ONLY || pasteDlg.open) return;
  if (e.metaKey && (e.code === "KeyR" || e.code === "KeyW" || e.code === "KeyT" || e.code === "KeyL" || e.code === "KeyV")) return;
  e.preventDefault();
  e.stopPropagation();
  const code = e.code === "CapsLock" ? "ZenkakuHankaku" : e.code;
  pressed.delete(code);
  sendKey(code, false);
}});

window.addEventListener("load", () => stage.focus());
</script>
</body>
</html>
"""
