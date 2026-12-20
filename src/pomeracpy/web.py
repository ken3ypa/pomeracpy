def render_html(width: int, height: int, read_only: bool = False, has_backlight: bool = True) -> str:
    ro_flag = "true" if read_only else "false"
    bl_style = "" if has_backlight else "display:none"
    input_style = "display:none" if read_only else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>pomeracpy ({width}x{height})</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; height: 100%; background: #0f111a; color: #c0caf5;
    font-family: -apple-system, BlinkMacSystemFont, "SF Mono", Menlo, monospace;
    display: flex; flex-direction: column; overflow: hidden;
  }}
  header {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 14px; background: #1a1b26; border-bottom: 1px solid #292e42;
    gap: 10px; flex-wrap: wrap;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 13px; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; background: #9ece6a; box-shadow: 0 0 8px #9ece6a; }}
  .dot.off {{ background: #f7768e; box-shadow: none; }}
  .tools {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  button {{
    background: #24283b; color: #c0caf5; border: 1px solid #3b4261;
    border-radius: 6px; padding: 5px 10px; font-size: 12px; cursor: pointer;
    font-family: inherit;
  }}
  button:hover {{ background: #2f3549; border-color: #7aa2f7; }}
  button.accent {{ background: #7aa2f7; color: #1a1b26; border-color: #7aa2f7; font-weight: 700; }}
  main {{
    flex: 1; display: flex; align-items: center; justify-content: center;
    padding: 12px; outline: none;
  }}
  .bezel {{
    position: relative; background: #000; border-radius: 10px; padding: 8px;
    border: 2px solid #292e42; box-shadow: 0 18px 50px rgba(0,0,0,0.6);
    max-width: 100%; max-height: 100%; display: flex;
  }}
  .bezel.active {{ border-color: #7aa2f7; }}
  #screen {{
    display: block; max-width: calc(100vw - 44px); max-height: calc(100vh - 90px);
    width: auto; height: auto; image-rendering: crisp-edges; border-radius: 4px;
    user-select: none; -webkit-user-drag: none;
  }}
  .hint {{ font-size: 11px; color: #565f89; }}
  dialog {{
    background: #1a1b26; color: #c0caf5; border: 1px solid #3b4261;
    border-radius: 10px; padding: 16px; width: min(520px, 92vw);
  }}
  dialog::backdrop {{ background: rgba(0, 0, 0, 0.65); }}
  textarea {{
    width: 100%; min-height: 110px; background: #0f111a; color: #c0caf5;
    border: 1px solid #3b4261; border-radius: 6px; padding: 8px;
    font-family: inherit; font-size: 13px; resize: vertical;
  }}
  .dlg-actions {{ display: flex; justify-content: flex-end; gap: 8px; margin-top: 10px; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="dot" id="dot"></span>
    <span>POMERACPY</span>
    <span class="hint">{width}x{height}</span>
    <span class="hint" id="state">Click screen to capture keys</span>
  </div>
  <div class="tools">
    <button style="{input_style}" onclick="tap('ZenkakuHankaku')" title="Toggle Japanese IME">IME</button>
    <button style="{input_style}" onclick="tap('Escape')">Esc</button>
    <button style="{input_style}" onclick="combo('ControlLeft','KeyC')">Ctrl+C</button>
    <button style="{input_style}" onclick="combo('ControlLeft','KeyD')">Ctrl+D</button>
    <button style="{input_style}" onclick="openPaste()">Paste</button>
    <button style="{bl_style}" onclick="act('bright_down')">Bri-</button>
    <button style="{bl_style}" onclick="act('bright_up')">Bri+</button>
    <button class="accent" onclick="toggleFull()">Full</button>
  </div>
</header>
<main id="stage" tabindex="0">
  <div class="bezel" id="bezel">
    <img id="screen" src="/stream" alt="Linux framebuffer stream">
  </div>
</main>
<dialog id="pasteDlg">
  <div style="font-weight:700;margin-bottom:8px;">Paste ASCII text to device</div>
  <textarea id="pasteBox" placeholder="Paste command or URL here..."></textarea>
  <div class="dlg-actions">
    <button onclick="closePaste()">Cancel</button>
    <button class="accent" onclick="submitPaste()">Send</button>
  </div>
</dialog>
<script>
const READ_ONLY = {ro_flag};
const stage = document.getElementById("stage");
const bezel = document.getElementById("bezel");
const stateEl = document.getElementById("state");
const dot = document.getElementById("dot");
const pasteDlg = document.getElementById("pasteDlg");
const pasteBox = document.getElementById("pasteBox");
const pressed = new Set();

function sendKey(code, down) {{
  if (READ_ONLY) return;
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
    fetch("/paste", {{
      method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{text}})
    }}).catch(() => {{}});
  }}
  closePaste();
}}

function toggleFull() {{
  if (!document.fullscreenElement) document.documentElement.requestFullscreen();
  else document.exitFullscreen();
  stage.focus();
}}

function setActive(on) {{
  bezel.classList.toggle("active", on && !READ_ONLY);
  dot.classList.toggle("off", !on);
  if (READ_ONLY) {{
    stateEl.textContent = "Read-only mirror";
  }} else {{
    stateEl.textContent = on ? "Keyboard active (Cmd+V to paste)" : "Click screen to capture keys";
  }}
}}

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
          fetch("/paste", {{
            method: "POST",
            headers: {{"Content-Type": "application/json"}},
            body: JSON.stringify({{text}})
          }}).catch(() => {{}});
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
