"""
Built-in web UI server for CodeCanvas.

Provides a lightweight local HTTP server that serves a single-page
application for visually editing and previewing code screenshots.
Uses only Python's standard library ``http.server`` module (no
external web framework required).
"""

from __future__ import annotations

import base64
import io
import json
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse, parse_qs

from .renderer import CodeCanvas
from .themes import ThemeManager, THEMES
from .templates import TemplateManager


# ---------------------------------------------------------------------------
# HTML / CSS / JS for the single-page application
# ---------------------------------------------------------------------------

_WEB_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CodeCanvas - Code Screenshot Beautifier</title>
<style>
  :root {
    --bg: #0f0f17;
    --surface: #1a1a2e;
    --border: #2a2a4a;
    --text: #e0e0f0;
    --text-dim: #8888aa;
    --accent: #7c6aef;
    --accent-hover: #9580ff;
    --radius: 8px;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
  }
  header h1 { font-size: 20px; font-weight: 600; }
  header h1 span { color: var(--accent); }
  .badge {
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 12px;
    background: var(--accent);
    color: #fff;
  }
  .container {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0;
    height: calc(100vh - 57px);
  }
  .panel {
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .panel-left { border-right: 1px solid var(--border); }
  .toolbar {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 16px;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    flex-wrap: wrap;
  }
  .toolbar label {
    font-size: 12px;
    color: var(--text-dim);
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .toolbar select, .toolbar input[type="text"], .toolbar input[type="number"] {
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
    outline: none;
  }
  .toolbar select:focus, .toolbar input:focus {
    border-color: var(--accent);
  }
  .toolbar input[type="checkbox"] {
    accent-color: var(--accent);
  }
  .btn {
    padding: 6px 16px;
    border: none;
    border-radius: var(--radius);
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s;
  }
  .btn-primary { background: var(--accent); color: #fff; }
  .btn-primary:hover { background: var(--accent-hover); }
  .btn-secondary { background: var(--border); color: var(--text); }
  .btn-secondary:hover { background: #3a3a5a; }
  textarea {
    flex: 1;
    resize: none;
    background: var(--bg);
    color: var(--text);
    border: none;
    padding: 16px;
    font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 13px;
    line-height: 1.6;
    outline: none;
    tab-size: 4;
  }
  .preview-area {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
    overflow: auto;
    background: repeating-conic-gradient(#1a1a2e 0% 25%, #15152a 0% 50%) 50% / 20px 20px;
  }
  .preview-area img {
    max-width: 100%;
    max-height: 100%;
    border-radius: var(--radius);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
  }
  .placeholder {
    color: var(--text-dim);
    text-align: center;
    font-size: 14px;
  }
  .status-bar {
    padding: 6px 16px;
    border-top: 1px solid var(--border);
    background: var(--surface);
    font-size: 11px;
    color: var(--text-dim);
  }
  @media (max-width: 768px) {
    .container { grid-template-columns: 1fr; }
    .panel-left { border-right: none; border-bottom: 1px solid var(--border); height: 50vh; }
  }
</style>
</head>
<body>
<header>
  <h1><span>Code</span>Canvas</h1>
  <span class="badge">v1.0.0</span>
</header>
<div class="container">
  <!-- Editor Panel -->
  <div class="panel panel-left">
    <div class="toolbar">
      <label>Theme
        <select id="theme">
          <!-- Populated by JS -->
        </select>
      </label>
      <label>Window
        <select id="windowStyle">
          <option value="macos">macOS</option>
          <option value="windows">Windows</option>
          <option value="linux">Linux</option>
          <option value="none">None</option>
        </select>
      </label>
      <label>Font Size
        <input type="number" id="fontSize" value="16" min="10" max="32" style="width:60px">
      </label>
      <label>Padding
        <input type="number" id="padding" value="40" min="0" max="100" style="width:60px">
      </label>
      <label><input type="checkbox" id="lineNumbers" checked> Lines</label>
      <label><input type="checkbox" id="shadow" checked> Shadow</label>
      <label>Language
        <select id="language">
          <option value="auto">Auto</option>
          <option value="python">Python</option>
          <option value="javascript">JavaScript</option>
          <option value="typescript">TypeScript</option>
          <option value="java">Java</option>
          <option value="go">Go</option>
          <option value="rust">Rust</option>
          <option value="c">C</option>
          <option value="cpp">C++</option>
          <option value="html">HTML</option>
          <option value="css">CSS</option>
          <option value="json">JSON</option>
          <option value="sql">SQL</option>
          <option value="bash">Bash</option>
          <option value="ruby">Ruby</option>
          <option value="swift">Swift</option>
          <option value="kotlin">Kotlin</option>
        </select>
      </label>
      <div style="flex:1"></div>
      <button class="btn btn-primary" onclick="render()">Render</button>
      <button class="btn btn-secondary" onclick="downloadImage()">Download</button>
    </div>
    <textarea id="codeEditor" spellcheck="false" placeholder="Paste or type your code here...">def fibonacci(n: int) -> list[int]:
    &quot;&quot;&quot;Generate Fibonacci sequence up to n numbers.&quot;&quot;&quot;
    if n &lt;= 0:
        return []
    if n == 1:
        return [0]

    sequence = [0, 1]
    for i in range(2, n):
        sequence.append(sequence[-1] + sequence[-2])

    return sequence


# Example usage
result = fibonacci(10)
print(f&quot;Fibonacci: {result}&quot;)
# Output: Fibonacci: [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]</textarea>
  </div>
  <!-- Preview Panel -->
  <div class="panel">
    <div class="preview-area" id="previewArea">
      <div class="placeholder" id="placeholder">
        Click <strong>Render</strong> to generate a preview
      </div>
    </div>
  </div>
</div>
<div class="status-bar" id="statusBar">Ready</div>

<script>
// --- State ---
let lastImageData = null;

// --- Init ---
document.addEventListener('DOMContentLoaded', async () => {
  await loadThemes();
});

async function loadThemes() {
  try {
    const resp = await fetch('/api/themes');
    const data = await resp.json();
    const sel = document.getElementById('theme');
    sel.innerHTML = '';
    data.themes.forEach(t => {
      const opt = document.createElement('option');
      opt.value = t;
      opt.textContent = t;
      sel.appendChild(opt);
    });
    sel.value = 'dracula';
  } catch(e) {
    console.error('Failed to load themes:', e);
  }
}

// --- Render ---
async function render() {
  const code = document.getElementById('codeEditor').value;
  if (!code.trim()) return;

  const statusBar = document.getElementById('statusBar');
  statusBar.textContent = 'Rendering...';

  const config = {
    theme: document.getElementById('theme').value,
    window_style: document.getElementById('windowStyle').value,
    font_size: parseInt(document.getElementById('fontSize').value) || 16,
    padding: parseInt(document.getElementById('padding').value) || 40,
    line_numbers: document.getElementById('lineNumbers').checked,
    shadow: document.getElementById('shadow').checked,
    language: document.getElementById('language').value,
    export_scale: 2,
  };

  try {
    const resp = await fetch('/api/render', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, config }),
    });
    const data = await resp.json();
    if (data.error) {
      statusBar.textContent = 'Error: ' + data.error;
      return;
    }
    lastImageData = data.image;
    const area = document.getElementById('previewArea');
    const ph = document.getElementById('placeholder');
    if (ph) ph.remove();
    // Remove old image if any
    const oldImg = area.querySelector('img');
    if (oldImg) oldImg.remove();
    const img = document.createElement('img');
    img.src = 'data:image/png;base64,' + data.image;
    area.appendChild(img);
    statusBar.textContent = 'Rendered successfully';
  } catch(e) {
    statusBar.textContent = 'Error: ' + e.message;
  }
}

// --- Download ---
function downloadImage() {
  if (!lastImageData) {
    alert('Nothing to download. Render first!');
    return;
  }
  const a = document.createElement('a');
  a.href = 'data:image/png;base64,' + lastImageData;
  a.download = 'codecanvas_screenshot.png';
  a.click();
}

// --- Keyboard shortcut ---
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault();
    render();
  }
});
</script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# HTTP request handler
# ---------------------------------------------------------------------------

class _RequestHandler(BaseHTTPRequestHandler):
    """Handle API requests for the CodeCanvas web UI."""

    # Shared state set by WebServer.start()
    _theme_manager: ThemeManager = ThemeManager()  # type: ignore[assignment]
    _template_manager: TemplateManager = TemplateManager()  # type: ignore[assignment]

    # Suppress default stderr logging for cleaner output
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_html()
        elif path == "/api/themes":
            self._api_list_themes()
        elif path == "/api/templates":
            self._api_list_templates()
        else:
            self._respond(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/render":
            self._api_render()
        else:
            self._respond(404, {"error": "Not found"})

    # -- Handlers ---------------------------------------------------------

    def _serve_html(self) -> None:
        content = _WEB_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _api_list_themes(self) -> None:
        themes = self._theme_manager.list_themes()
        self._respond(200, {"themes": themes})

    def _api_list_templates(self) -> None:
        templates = self._template_manager.list_templates()
        self._respond(200, {"templates": templates})

    def _api_render(self) -> None:
        try:
            body = self._read_json_body()
        except Exception as exc:
            self._respond(400, {"error": f"Invalid request body: {exc}"})
            return

        code = body.get("code", "")
        if not code:
            self._respond(400, {"error": "No code provided"})
            return

        config = body.get("config", {})
        try:
            renderer = CodeCanvas(config=config)
            image = renderer._create_image(code, config.get("language", "auto"))

            # Encode to base64 PNG
            buf = io.BytesIO()
            image.save(buf, format="PNG", optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")

            self._respond(200, {"image": b64})
        except Exception as exc:
            self._respond(500, {"error": str(exc)})

    # -- Helpers ----------------------------------------------------------

    def _read_json_body(self) -> Dict:
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        return json.loads(raw) if raw else {}

    def _respond(self, status: int, data: Dict) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(payload)


# ---------------------------------------------------------------------------
# Web server
# ---------------------------------------------------------------------------

class WebServer:
    """Local web server for interactive code screenshot editing.

    Serves a single-page HTML/CSS/JS application that communicates with
    a lightweight JSON API to render code screenshots in real time.

    Parameters
    ----------
    host:
        Bind address (default ``127.0.0.1``).
    port:
        TCP port to listen on (default ``8420``).
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 8420) -> None:
        self.host: str = host
        self.port: int = port
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Start the web server (non-blocking).

        The server runs in a background daemon thread.  Call
        :meth:`stop` to shut it down.
        """
        # Inject shared state into the handler class
        _RequestHandler._theme_manager = ThemeManager()
        _RequestHandler._template_manager = TemplateManager()

        self._server = HTTPServer((self.host, self.port), _RequestHandler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        print(f"CodeCanvas Web UI running at http://{self.host}:{self.port}")
        print("Press Ctrl+C to stop.")

    def stop(self) -> None:
        """Shut down the web server."""
        if self._server:
            self._server.shutdown()
            self._server = None
        print("Web server stopped.")

    def block(self) -> None:
        """Block the main thread until interrupted (Ctrl+C).

        Convenience method for scripts that start the server and want
        to keep running until the user interrupts.
        """
        try:
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
