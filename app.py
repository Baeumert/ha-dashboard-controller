#!/usr/bin/env python3
import json
import os
import secrets
import subprocess
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

CONFIG_PATH = Path(__file__).parent / "config.json"
SCRIPTS_DIR = Path(__file__).parent
HA_DASH_HOME = Path("/home/ronny/ha-dash.sh")
HA_DASH_PROJECT = SCRIPTS_DIR / "ha-dash.sh"


def load_config():
    if not CONFIG_PATH.exists():
        defaults = {
            "dashboard_url": "https://homeassistant.baeumert.eu/magicmirror-dash/0?kiosk",
            "webhook_token": secrets.token_hex(32),
            "port": 5000,
            "wayland_display": "wayland-0",
            "xdg_runtime_dir": "/run/user/1000",
            "hdmi_output": "HDMI-A-1",
        }
        CONFIG_PATH.write_text(json.dumps(defaults, indent=2))
    return json.loads(CONFIG_PATH.read_text())


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2))


def get_ha_dash_status():
    try:
        result = subprocess.run(
            ["pm2", "jlist"], capture_output=True, text=True, timeout=5
        )
        processes = json.loads(result.stdout)
        for proc in processes:
            if proc.get("name") == "ha-dash":
                return proc.get("pm2_env", {}).get("status", "unknown")
    except Exception:
        pass
    return "unknown"


def get_screen_status():
    cfg = load_config()
    env = os.environ.copy()
    env["WAYLAND_DISPLAY"] = cfg["wayland_display"]
    env["XDG_RUNTIME_DIR"] = cfg["xdg_runtime_dir"]
    try:
        result = subprocess.run(
            ["wlr-randr"], capture_output=True, text=True, timeout=5, env=env
        )
        output = result.stdout
        # Find the configured output block and check Enabled status
        hdmi = cfg["hdmi_output"]
        lines = output.splitlines()
        in_block = False
        for line in lines:
            if line.startswith(hdmi):
                in_block = True
            elif in_block and "Enabled:" in line:
                return "on" if "yes" in line else "off"
            elif in_block and line and not line.startswith(" ") and not line.startswith("\t"):
                in_block = False
    except Exception:
        pass
    return "unknown"


def pm2_command(action, name="ha-dash"):
    subprocess.run(["pm2", action, name], capture_output=True, timeout=10)


def run_script(script_name):
    script = SCRIPTS_DIR / script_name
    subprocess.run([str(script)], capture_output=True, timeout=10)


def regenerate_ha_dash_sh(url):
    content = (
        "#!/bin/bash\n\n"
        "export WAYLAND_DISPLAY=wayland-0\n"
        "export XDG_RUNTIME_DIR=/run/user/1000\n\n"
        f"/usr/bin/chromium-browser '{url}' \\\n"
        "  --ozone-platform=wayland \\\n"
        "  --disable-gpu-sandbox \\\n"
        "  --kiosk --noerrdialogs --disable-infobars \\\n"
        "  --no-first-run --start-maximized --hide-scrollbars \\\n"
        "  --user-data-dir=/home/ronny/.config/chromium-kiosk \\\n"
        "  --password-store=basic \\\n"
        "  --force-dark-mode --enable-features=WebContentsForceDark\n"
    )
    for path in (HA_DASH_HOME, HA_DASH_PROJECT):
        path.write_text(content)
        path.chmod(0o755)


def check_token():
    cfg = load_config()
    expected = cfg["webhook_token"]
    token = (
        request.headers.get("X-Webhook-Token")
        or request.args.get("token")
        or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    )
    return token == expected


def require_token(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not check_token():
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


# ── Web UI ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    cfg = load_config()
    return render_template("index.html", config=cfg)


# ── Status API ────────────────────────────────────────────────────────────────

@app.route("/api/status")
def api_status():
    cfg = load_config()
    return jsonify({
        "ha_dash": get_ha_dash_status(),
        "screen": get_screen_status(),
        "dashboard_url": cfg["dashboard_url"],
    })


# ── Control API ───────────────────────────────────────────────────────────────

@app.route("/api/ha-dash/start", methods=["GET", "POST"])
def api_ha_dash_start():
    pm2_command("start")
    return jsonify({"ok": True})


@app.route("/api/ha-dash/stop", methods=["GET", "POST"])
def api_ha_dash_stop():
    pm2_command("stop")
    return jsonify({"ok": True})


@app.route("/api/screen/on", methods=["GET", "POST"])
def api_screen_on():
    run_script("screen_on.sh")
    return jsonify({"ok": True})


@app.route("/api/screen/off", methods=["GET", "POST"])
def api_screen_off():
    run_script("screen_off.sh")
    return jsonify({"ok": True})


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    cfg = load_config()
    data = request.get_json(silent=True) or request.form
    new_url = data.get("dashboard_url", "").strip()
    if new_url:
        cfg["dashboard_url"] = new_url
        save_config(cfg)
        regenerate_ha_dash_sh(new_url)
        pm2_command("restart")
    return jsonify({"ok": True, "dashboard_url": cfg["dashboard_url"]})


# ── Webhook API (Token-geschützt) ─────────────────────────────────────────────

@app.route("/webhook/screen-on", methods=["GET", "POST"])
@require_token
def webhook_screen_on():
    run_script("screen_on.sh")
    return jsonify({"ok": True})


@app.route("/webhook/screen-off", methods=["GET", "POST"])
@require_token
def webhook_screen_off():
    run_script("screen_off.sh")
    return jsonify({"ok": True})


@app.route("/webhook/ha-dash-start", methods=["GET", "POST"])
@require_token
def webhook_ha_dash_start():
    pm2_command("start")
    return jsonify({"ok": True})


@app.route("/webhook/ha-dash-stop", methods=["GET", "POST"])
@require_token
def webhook_ha_dash_stop():
    pm2_command("stop")
    return jsonify({"ok": True})


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cfg = load_config()
    app.run(host="0.0.0.0", port=cfg["port"], debug=False)
