# HA Dashboard Controller

Ein vollständiges Kiosk-Dashboard-System für Home Assistant auf einem Raspberry Pi mit Wayland. Zeigt das HA-Dashboard in einem Vollbild-Chromium-Browser an und bietet eine Web-Oberfläche sowie Webhook-API zur Steuerung.

## Features

- **Kiosk-Modus** — Chromium öffnet das HA-Dashboard vollständig im Vollbild (kein UI-Chrome)
- **Web-Oberfläche** — Dark-Theme Dashboard zur Steuerung über den Browser (`http://<Pi-IP>:5000`)
- **Webhook-API** — Token-gesicherte Endpunkte für Home Assistant Automatisierungen und Node-RED
- **Bildschirmsteuerung** — HDMI-Monitor per Wayland (`wlr-randr`) ein- und ausschalten
- **Dark Mode** — Chromium signalisiert `prefers-color-scheme: dark`, HA wechselt automatisch
- **Autostart** — Alle Dienste starten via PM2 automatisch bei jedem Neustart

## Voraussetzungen

- Raspberry Pi mit Debian/Raspberry Pi OS (Bookworm)
- Wayland-Compositor (labwc, sway o.ä.)
- Folgende Pakete installiert:
  - `chromium-browser`
  - `wlr-randr`
  - `python3` + `python3-flask`
  - `pm2` (Node.js Process Manager)

## Installation

### 1. Repository klonen

```bash
git clone <repo-url> ~/HA-Daschboard
cd ~/HA-Daschboard
```

### 2. Konfiguration anpassen

```bash
cp config.json.example config.json   # falls vorhanden, sonst wird config.json beim ersten Start auto-generiert
```

Die Datei `config.json` wird beim ersten Start von `app.py` automatisch mit Standardwerten erstellt, inklusive eines zufällig generierten Webhook-Tokens.

### 3. Web-Controller als PM2-Dienst registrieren

```bash
chmod +x ha-ctrl.sh
pm2 start ha-ctrl.sh --name ha-ctrl --interpreter bash
pm2 save
```

### 4. Kiosk-Browser registrieren

```bash
pm2 start /home/ronny/ha-dash.sh --name ha-dash --interpreter bash
pm2 save
```

> **Hinweis:** Der PM2-Dienst `pm2-<user>.service` muss als systemd-Dienst aktiviert sein, damit PM2 beim Booten startet:
> ```bash
> pm2 startup
> # Den ausgegebenen Befehl als root ausführen
> pm2 save
> ```

## Projektstruktur

```
HA-Daschboard/
├── app.py              # Flask Web-App (Routen, API, Webhook)
├── config.json         # Laufzeit-Konfiguration (wird auto-generiert)
├── ha-ctrl.sh          # PM2-Launcher für die Flask-App
├── ha-dash.sh          # Startet Chromium im Kiosk-Modus
├── screen_on.sh        # Schaltet HDMI-Monitor ein (wlr-randr)
├── screen_off.sh       # Schaltet HDMI-Monitor aus (wlr-randr)
└── templates/
    └── index.html      # Dark-Theme Web-UI
```

## Konfiguration

`config.json` wird automatisch erstellt und kann über die Web-UI bearbeitet werden:

| Parameter | Beschreibung | Standard |
|---|---|---|
| `dashboard_url` | HA-Dashboard URL | `https://…/magicmirror-dash/0?kiosk` |
| `webhook_token` | Sicherheitstoken für Webhooks (auto-generiert) | — |
| `port` | Port der Flask-App | `5000` |
| `wayland_display` | Wayland-Socket | `wayland-0` |
| `xdg_runtime_dir` | XDG Runtime-Verzeichnis | `/run/user/1000` |
| `hdmi_output` | HDMI-Ausgang (wlr-randr) | `HDMI-A-1` |

## Web-Oberfläche

Erreichbar unter `http://<Pi-IP>:5000`

![Web UI](https://via.placeholder.com/560x400/161b22/e6edf3?text=HA+Dashboard+Controller)

- **Status-Anzeige** — Kiosk (online/gestoppt) und Bildschirm (an/aus), aktualisiert sich alle 5 Sekunden
- **Steuerung** — Start/Stop Kiosk, Bildschirm An/Aus per Klick
- **Konfiguration** — Dashboard-URL direkt ändern, Neustart wird automatisch ausgelöst
- **Webhook-Referenz** — Fertige URLs mit Token zum Kopieren

## Webhook-API

Alle Webhooks akzeptieren `GET` und `POST`. Der Token wird in drei Formaten akzeptiert:

| Format | Beispiel |
|---|---|
| Query-Parameter | `?token=<TOKEN>` |
| HTTP-Header | `X-Webhook-Token: <TOKEN>` |
| Bearer-Token | `Authorization: Bearer <TOKEN>` |

### Endpunkte

| Endpunkt | Aktion |
|---|---|
| `/webhook/screen-on` | Monitor einschalten |
| `/webhook/screen-off` | Monitor ausschalten |
| `/webhook/ha-dash-start` | Kiosk starten |
| `/webhook/ha-dash-stop` | Kiosk stoppen |

### Beispiel: cURL

```bash
TOKEN="<dein-token>"
PI="10.11.11.215"

# Monitor ausschalten
curl -X POST "http://$PI:5000/webhook/screen-off?token=$TOKEN"

# Monitor einschalten
curl "http://$PI:5000/webhook/screen-on?token=$TOKEN"
```

## Home Assistant Integration

### rest_command (configuration.yaml)

```yaml
rest_command:
  kiosk_screen_off:
    url: "http://10.11.11.215:5000/webhook/screen-off"
    method: POST
    params:
      token: "!secret ha_ctrl_token"

  kiosk_screen_on:
    url: "http://10.11.11.215:5000/webhook/screen-on"
    method: POST
    params:
      token: "!secret ha_ctrl_token"

  kiosk_stop:
    url: "http://10.11.11.215:5000/webhook/ha-dash-stop"
    method: POST
    params:
      token: "!secret ha_ctrl_token"

  kiosk_start:
    url: "http://10.11.11.215:5000/webhook/ha-dash-start"
    method: POST
    params:
      token: "!secret ha_ctrl_token"
```

### secrets.yaml

```yaml
ha_ctrl_token: "<dein-webhook-token>"
```

### Automatisierungs-Beispiel

```yaml
automation:
  - alias: "Kiosk: Bildschirm nachts ausschalten"
    trigger:
      - platform: time
        at: "23:00:00"
    action:
      - service: rest_command.kiosk_screen_off

  - alias: "Kiosk: Bildschirm morgens einschalten"
    trigger:
      - platform: time
        at: "07:00:00"
    action:
      - service: rest_command.kiosk_screen_on
```

## Node-RED Integration

Einfachster Flow:

```
[Inject] → [HTTP Request]
  Method: POST
  URL: http://10.11.11.215:5000/webhook/screen-off?token={{env.HA_CTRL_TOKEN}}
```

Token als Node-RED Umgebungsvariable `HA_CTRL_TOKEN` speichern.

## HA Dark Mode

Damit HA automatisch auf Dark Mode wechselt:

1. In HA unter **Profil → Erscheinungsbild → "Folge dem System-Design"** aktivieren
2. Chromium übergibt automatisch `prefers-color-scheme: dark` (via `--force-dark-mode`)

## Troubleshooting

### Kiosk zeigt Login-Bildschirm nach Neustart

Die HA-Session ist abgelaufen. Einmalig im Browser einloggen und dabei **"Angemeldet bleiben"** aktivieren. Das Chromium-Profil liegt unter `~/.config/chromium-kiosk/` und bleibt persistent.

Dauerlösung: HA `trusted_networks` Auth-Provider konfigurieren (Pi-IP whitelisten).

### PM2-Dienste prüfen

```bash
pm2 list                        # Status aller Prozesse
pm2 logs ha-dash --lines 50     # Chromium-Logs
pm2 logs ha-ctrl --lines 50     # Flask-App-Logs
```

### Web-Controller neu starten

```bash
pm2 restart ha-ctrl
```

### Kiosk manuell neu starten

```bash
pm2 restart ha-dash
```
