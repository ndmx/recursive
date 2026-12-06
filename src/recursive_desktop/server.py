"""Local HTTP UI for the Recursive desktop runner."""

from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from recursive_desktop import runner, store, updates

HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Recursive</title>
  <style>
    :root { --ink:#1a2420; --soft:#4a5852; --paper:#f7f4ee; --line:rgba(26,36,32,.12); --accent:#2a6b52; }
    * { box-sizing: border-box; }
    body { margin:0; font: 16px/1.5 "Iowan Old Style", "Palatino Linotype", Palatino, serif; color:var(--ink); background:var(--paper); }
    header { padding:1.25rem 1.5rem; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; gap:1rem; align-items:baseline; }
    header strong { font-family: system-ui, sans-serif; letter-spacing:.08em; text-transform:uppercase; font-size:.85rem; }
    main { display:grid; grid-template-columns: 1.1fr .9fr; gap:0; min-height: calc(100vh - 64px); }
    section { padding:1.5rem; }
    section + section { border-left:1px solid var(--line); }
    h1 { font-size:1.6rem; margin:0 0 .75rem; font-family: system-ui, sans-serif; letter-spacing:-.02em; }
    h2 { font-size:1rem; margin:1.5rem 0 .5rem; font-family: system-ui, sans-serif; letter-spacing:.04em; text-transform:uppercase; }
    p, label { color:var(--soft); }
    label { display:block; font-family:system-ui,sans-serif; font-size:.75rem; letter-spacing:.08em; text-transform:uppercase; margin:1rem 0 .35rem; }
    input, select, textarea { width:100%; padding:.7rem .8rem; border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:8px; font:inherit; }
    textarea { min-height: 220px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.85rem; }
    .row { display:flex; gap:.6rem; flex-wrap:wrap; margin-top:1rem; align-items:center; }
    button { border:0; border-radius:999px; padding:.7rem 1.1rem; font:600 .8rem system-ui,sans-serif; letter-spacing:.06em; text-transform:uppercase; cursor:pointer; }
    button.primary { background:var(--ink); color:var(--paper); }
    button.ghost { background:transparent; border:1px solid var(--line); color:var(--ink); }
    .runs { list-style:none; margin:0; padding:0; display:grid; gap:.75rem; max-height:55vh; overflow:auto; }
    .runs li { border:1px solid var(--line); border-radius:10px; padding:.8rem 1rem; background:#fff; }
    .runs li.ok { border-color: rgba(42,107,82,.35); }
    .runs li.fail { border-color: rgba(160,60,40,.35); }
    .meta { font-family:system-ui,sans-serif; font-size:.75rem; color:var(--soft); }
    .note { font-size:.92rem; margin-top:1rem; }
    .banner { display:none; margin:1rem 1.5rem 0; padding:.9rem 1rem; border:1px solid rgba(42,107,82,.35); border-radius:12px; background:#eef6f1; }
    .banner.show { display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; align-items:center; }
    .check { display:flex; gap:.6rem; align-items:flex-start; margin-top:1rem; color:var(--ink); font-family:system-ui,sans-serif; font-size:.9rem; }
    .status { font-family:system-ui,sans-serif; font-size:.85rem; color:var(--soft); }
    .status.ok { color:var(--accent); }
    .status.err { color:#a03c28; }
    @media (max-width: 900px) { main { grid-template-columns: 1fr; } section + section { border-left:0; border-top:1px solid var(--line); } }
  </style>
</head>
<body>
  <header>
    <strong>Recursive</strong>
    <span class="meta">BYO keys / harness · logs stay on this machine · v__APP_VERSION__</span>
  </header>
  <div id="update-banner" class="banner">
    <div><strong>Update available</strong> <span id="update-banner-text" class="meta"></span></div>
    <div class="row" style="margin:0">
      <a class="primary" id="update-banner-link" href="#" target="_blank" rel="noreferrer" style="text-decoration:none;display:inline-block">Get update</a>
      <button class="primary" id="update-banner-restart" type="button">Quit app to reopen</button>
      <button class="ghost" id="update-banner-dismiss" type="button">Later</button>
    </div>
  </div>
  <main>
    <section>
      <h1>Research runner</h1>
      <p class="note">Point Recursive at a project, run a bounded script, and keep every attempt here — not lost in a chat transcript.</p>
      <label>Project directory</label>
      <input id="project" placeholder="/path/to/recursive or another project" />
      <label>Preset</label>
      <select id="preset">
        <option value="mini_world">Miniature world demo</option>
        <option value="tests">Mini-world tests</option>
        <option value="custom">Custom command</option>
      </select>
      <label>Custom command (optional)</label>
      <input id="custom" placeholder="uv run python scripts/run_reconstructed.py" />
      <label>Driver</label>
      <select id="driver">
        <option value="none">None — run scripts only</option>
        <option value="api">API key driver (configured outside)</option>
        <option value="harness">External harness (Claude / Codex / Grok / Cursor)</option>
      </select>
      <label>Driver note</label>
      <input id="driver_note" placeholder="How this machine’s harness should drive Recursive" />

      <h2>Updates</h2>
      <p class="note" style="margin-top:0">Checks GitHub Releases. Automatic mode only notifies — you still confirm install.</p>
      <label class="check">
        <input type="checkbox" id="updates_automatic" />
        <span>Check for updates automatically when Recursive opens</span>
      </label>
      <div class="row">
        <button class="ghost" id="checkUpdates" type="button">Check for updates</button>
        <a class="ghost" id="updatesDownload" href="#" target="_blank" rel="noreferrer" hidden style="text-decoration:none;display:inline-block">Download update</a>
        <button class="primary" id="updatesRestart" type="button" hidden>Quit app to reopen</button>
      </div>
      <p id="updatesStatus" class="status"></p>

      <div class="row">
        <button class="primary" id="run">Run</button>
        <button class="ghost" id="saveSettings">Save settings</button>
        <button class="ghost" id="refresh">Refresh history</button>
      </div>
      <label>Live log</label>
      <textarea id="log" readonly></textarea>
    </section>
    <section>
      <h1>Attempts</h1>
      <p class="note">Promoted, rejected, or still open — the notebook is this app.</p>
      <ul class="runs" id="runs"></ul>
    </section>
  </main>
  <script>
    const $ = (id) => document.getElementById(id);
    async function api(path, opts) {
      const res = await fetch(path, opts);
      return res.json();
    }
    function renderRuns(runs) {
      const root = $('runs');
      root.innerHTML = '';
      for (const run of runs) {
        const li = document.createElement('li');
        li.className = run.ok ? 'ok' : 'fail';
        li.innerHTML = `<div class="meta">${run.created_at || ''} · exit ${run.exit_code} · ${run.duration_s}s</div>
          <div><strong>${run.preset || 'run'}</strong> — ${run.command || ''}</div>
          <div class="meta">${run.project_dir || ''}</div>
          <div class="row">
            <button class="ghost" data-id="${run.id}" data-act="load">Open log</button>
            <button class="ghost" data-id="${run.id}" data-act="delete">Delete</button>
          </div>`;
        root.appendChild(li);
      }
      root.querySelectorAll('button').forEach(btn => btn.addEventListener('click', async () => {
        const id = btn.getAttribute('data-id');
        const act = btn.getAttribute('data-act');
        if (act === 'delete') {
          await api('/api/runs/' + id, { method: 'DELETE' });
          refresh();
        } else {
          const runs = await api('/api/runs');
          const hit = runs.find(r => r.id === id);
          if (hit) $('log').value = (hit.stdout || '') + (hit.stderr ? '\\n\\n[stderr]\\n' + hit.stderr : '');
        }
      }));
    }
    function showUpdateResult(data) {
      const el = $('updatesStatus');
      const link = $('updatesDownload');
      const restart = $('updatesRestart');
      if (!data.ok) {
        el.textContent = data.error || 'Update check failed';
        el.className = 'status err';
        link.hidden = true;
        restart.hidden = true;
        return;
      }
      if (data.update_available) {
        el.textContent = `Update available: ${data.latest_tag} (you have v${data.current_version}). Download/install, then Quit app to reopen.`;
        el.className = 'status ok';
        link.href = data.release_url;
        link.hidden = false;
        restart.hidden = false;
      } else {
        el.textContent = `You're up to date (v${data.current_version})`;
        el.className = 'status ok';
        link.hidden = true;
        restart.hidden = true;
      }
    }
    async function quitForUpdate() {
      $('updatesStatus').textContent = 'Quitting… open Recursive again after it closes.';
      try {
        await api('/api/updates/quit', { method: 'POST' });
      } catch (_) {}
      try { window.close(); } catch (_) {}
    }
    async function refresh() {
      renderRuns(await api('/api/runs'));
      const settings = await api('/api/settings');
      $('project').value = settings.project_dir || '';
      $('driver').value = settings.driver || 'none';
      $('driver_note').value = settings.driver_note || '';
      $('updates_automatic').checked = !!(settings.updates && settings.updates.automatic);
    }
    async function maybeBanner() {
      const data = await api('/api/updates/status');
      if (data.ok && data.update_available && !data.dismissed) {
        const banner = $('update-banner');
        $('update-banner-text').textContent = `v${data.current_version} → ${data.latest_tag}`;
        $('update-banner-link').href = data.release_url;
        banner.classList.add('show');
      }
    }
    $('saveSettings').onclick = async () => {
      await api('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_dir: $('project').value,
          driver: $('driver').value,
          driver_note: $('driver_note').value,
          updates: { automatic: $('updates_automatic').checked },
        }),
      });
    };
    $('checkUpdates').onclick = async () => {
      $('updatesStatus').textContent = 'Checking…';
      $('updatesStatus').className = 'status';
      const data = await api('/api/updates/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ automatic: $('updates_automatic').checked }),
      });
      showUpdateResult(data);
    };
    $('update-banner-dismiss').onclick = async () => {
      await api('/api/updates/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dismiss: true }),
      });
      $('update-banner').classList.remove('show');
    };
    $('update-banner-restart').onclick = quitForUpdate;
    $('updatesRestart').onclick = quitForUpdate;
    $('run').onclick = async () => {
      $('log').value = 'Running…';
      const result = await api('/api/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_dir: $('project').value,
          preset: $('preset').value,
          custom: $('custom').value,
        }),
      });
      $('log').value = (result.stdout || '') + (result.stderr ? '\\n\\n[stderr]\\n' + result.stderr : '');
      refresh();
    };
    $('refresh').onclick = refresh;
    refresh();
    maybeBanner();
  </script>
</body>
</html>
""".replace("__APP_VERSION__", updates.APP_VERSION)


class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, payload) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, code: int, text: str) -> None:
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._html(200, HTML)
            return
        if path == "/api/settings":
            self._json(200, store.load_settings())
            return
        if path == "/api/runs":
            self._json(200, store.list_runs())
            return
        if path == "/api/updates/status":
            current = store.load_settings()
            prefs = current.get("updates") or {}
            out = {
                "ok": True,
                "app_version": updates.APP_VERSION,
                "automatic": bool(prefs.get("automatic")),
                "last_checked": prefs.get("last_checked") or "",
                "dismissed_tag": prefs.get("dismissed_tag") or "",
            }
            if prefs.get("automatic"):
                check = updates.check_for_update()
                out.update(check)
                out["dismissed"] = prefs.get("dismissed_tag") == check.get("latest_tag")
            self._json(200, out)
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            self._json(400, {"error": "invalid json"})
            return
        if path == "/api/settings":
            current = store.load_settings()
            current.update({k: payload.get(k, current.get(k)) for k in ("project_dir", "driver", "driver_note")})
            if isinstance(payload.get("updates"), dict):
                prefs = current.get("updates") or {}
                prefs["automatic"] = bool(payload["updates"].get("automatic", prefs.get("automatic")))
                current["updates"] = prefs
            store.save_settings(current)
            self._json(200, current)
            return
        if path == "/api/updates/check":
            current = store.load_settings()
            prefs = current.get("updates") or {}
            if "automatic" in payload:
                prefs["automatic"] = bool(payload.get("automatic"))
            result = updates.check_for_update()
            prefs["last_checked"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if payload.get("dismiss") and result.get("latest_tag"):
                prefs["dismissed_tag"] = str(result.get("latest_tag"))
            current["updates"] = prefs
            store.save_settings(current)
            result["automatic"] = bool(prefs.get("automatic"))
            result["last_checked"] = prefs.get("last_checked") or ""
            result["dismissed"] = prefs.get("dismissed_tag") == result.get("latest_tag")
            self._json(200, result)
            return
        if path == "/api/updates/quit":

            def _exit() -> None:
                time.sleep(0.5)
                os._exit(0)

            threading.Thread(target=_exit, daemon=True).start()
            self._json(
                200,
                {"ok": True, "message": "Quitting Recursive — open it again to use the new build."},
            )
            return
        if path == "/api/run":
            result = runner.run_command(
                project_dir=payload.get("project_dir") or "",
                preset=payload.get("preset") or "mini_world",
                custom=payload.get("custom") or None,
            )
            record = dict(result)
            store.save_run(record)
            self._json(200, record)
            return
        self._json(404, {"error": "not found"})

    def do_DELETE(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path.startswith("/api/runs/"):
            run_id = path.rsplit("/", 1)[-1]
            self._json(200, {"deleted": store.delete_run(run_id)})
            return
        self._json(404, {"error": "not found"})

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)
