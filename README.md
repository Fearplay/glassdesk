# GlassDesk — LAN Remote Desktop

Control your PC from a mobile phone or notebook over your local WiFi network. A Python server with a PyQt6 GUI displays a QR code; scan it on your mobile browser to see and control the PC screen in real time.

> **Disclaimer:** This software is intended **solely for personal and educational use** on **trusted, private networks** that you own or have explicit permission to use. It must **not** be used to access, monitor, or control any computer without the owner's informed consent. Unauthorized access to computer systems is illegal in most jurisdictions. The authors assume no liability for misuse. Use at your own risk.

## Features

- **Screen streaming** via WebSocket with JPEG compression and change detection
- **Full input control** — mouse (move, click, drag, scroll) and keyboard
- **Touch-to-mouse mapping** — tap, double tap, long press, drag, pinch-to-scroll
- **Multi-monitor support** — select which monitor to capture and control
- **Mobile zoom** — toggle zoom mode (ZM button) to pinch-zoom and pan the view on small screens
- **PyQt6 server GUI** — QR code, live status (clients, FPS, bandwidth), settings, log
- **Secure by default** — self-signed TLS (HTTPS/WSS only), 256-bit session token, rate limiting, input validation

## Requirements

- Python 3.10+
- Windows (primary), macOS/Linux (partial support)
- Both devices on the same local network (WiFi/LAN)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python run.py
```

1. The server GUI window opens with a QR code
2. Scan the QR code with your phone's camera
3. Accept the self-signed certificate warning in your browser (this is expected — the connection is still encrypted)
4. You now see and control the PC screen from your phone

## Server GUI Controls

| Button | Action |
|---|---|
| **Start / Stop** | Start or stop the HTTPS/WSS server |
| **New Token** | Regenerate the session token (disconnects all clients) |
| **Disconnect All** | Force-disconnect all connected clients and block reconnection |
| **Settings** | Configure monitor, port, JPEG quality, max FPS, input mode, max clients |

## Settings

| Setting | Default | Range |
|---|---|---|
| Monitor | 1 | 1–N (auto-detected) |
| Port | 8443 | 1024–65535 |
| JPEG Quality | 50 | 1–100 |
| Max FPS | 15 | 1–30 |
| Input Mode | Full Control | Full Control / View Only |
| Max Clients | 2 | 1–5 |

## Security

- All traffic is encrypted via TLS (self-signed certificate, generated fresh each session)
- Session token (256-bit) is required for both HTTP and WebSocket access
- Rate limiting: 5 failed auth attempts per IP in 60s triggers a 5-minute ban
- All client input is validated against a strict whitelist
- Message rate limit: 100 messages/second per client
- Origin header verification on WebSocket connections

## Architecture

```
PC (Server)                          Mobile (Client)
┌──────────────────┐    WSS/HTTPS    ┌──────────────────┐
│ PyQt6 GUI        │◄──────────────►│ Browser (canvas)  │
│ aiohttp backend  │                │ Touch → mouse     │
│ Screen capture   │                │ Virtual keyboard  │
│ Input simulation │                │ Zoom / pan mode   │
└──────────────────┘                └──────────────────┘
```

## Running Tests

```bash
pytest tests/ -v
```

## Limitations

- LAN only — not designed for internet access
- Self-signed certificate triggers a browser warning (expected and normal — the connection is still encrypted end-to-end)
- Latency depends on WiFi quality (typically 100–300ms at 15 FPS)
- May require administrator privileges on Windows for input simulation
- Single-user tool — not designed for multi-tenant use
- Do NOT use on public/shared WiFi networks

## License

This project is licensed under the **GNU General Public License v3.0** — see the [LICENSE](LICENSE) file for details.

PyQt6 is used under the GPL v3 license. All other dependencies (aiohttp, mss, pynput, Pillow, qrcode, cryptography) use permissive licenses (MIT, BSD, Apache 2.0, LGPL) that are compatible with GPL v3.

---

Made with [Cursor](https://cursor.com)
