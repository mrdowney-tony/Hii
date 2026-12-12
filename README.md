# Havells DigiTap Desktop & Web

Desktop and Web application for controlling **Havells smart lights** (`com.havells.digitap`), built with **Python**, **Starlette / Uvicorn** (Web + PWA), **PyQt6** (Desktop), **`tuya-device-sharing-sdk`**, and **TinyTuya**.

## Features
- **Email Sign-In & Region Profile**: Sign in with your email address and region (defaults to `India`).
- **3 Real Havells Smart Light Connection Modes** (plus built-in Virtual/Demo Sandbox):
  1. **DigiTap QR Account Link (`tuya_sharing`)**: Enter your **User Code** (`Me -> Settings -> Account and Security -> User Code`), generate the QR code, and scan it with `+ -> Scan` in the DigiTap Android app.
  2. **Tuya Cloud OpenAPI (`tinytuya.Cloud`)**: Connect with your Tuya IoT Project `Access ID` & `Access Secret` (`India`: `openapi.tuyain.com`) to import devices and Local Keys.
  3. **Local Wi-Fi Direct (`tinytuya.BulbDevice`)**: Scan your local Wi-Fi subnet (`Add Device -> Scan Wi-Fi Network`) or enter Device ID, Local IP, and Local Key when running locally on your home Wi-Fi.
- **Light Control Studio**:
  - Live glowing smart bulb preview, Power Switch, **White** warm-to-cool pad (`2700K`–`6500K`), **Color** 2D HSV spectrum pad, **Brightness** slider, saved presets (`+`), **Scene** moods, **Music** ambient cycle, and **Timer** countdown.
- **Scenes & Automation**: Create one-click **Tap-to-Run** scenes and daily scheduled **Automations**.
- **Installable PWA**: Open the web app in Chrome/Edge and click **Install DigiTap** to pin it as a standalone app.

## Run Locally

### Web App (`http://127.0.0.1:8000`)
Double-click **`Start_Web.bat`** or run:
```powershell
python web_app.py
```

### Desktop App (PyQt6)
Double-click **`DigiTap.bat`** or run:
```powershell
python main.py
```

## Deploy Free Online

All free-tier deployment files are included:

1. **Render.com (Recommended Free Tier — supports WebSockets + background timer loop)**:
   - Push this folder to a GitHub repo.
   - On [render.com](https://render.com), click **New + -> Blueprint** (uses `render.yaml`) or **New Web Service** (`pip install -r requirements-web.txt`, start command `uvicorn web.server:app --host 0.0.0.0 --port $PORT`).
2. **Vercel (Free Hobby Plan)**:
   - Push to GitHub and import into [vercel.com](https://vercel.com) (`vercel.json` + `api/index.py` are preconfigured).
3. **Hugging Face Spaces / Koyeb / Fly.io (Free Docker)**:
   - Deploy using the included `Dockerfile`.

## Run Tests

```powershell
python -m unittest discover -s tests -v
```
