# Proxmox Desktop Monitor

A lightweight Windows 11 system-tray application for monitoring a Proxmox VE node.

> **Status: early development (v0.1.0)**. UI and read-only API integration are implemented; a packaged Windows installer is not available yet.

## Features

- Windows notification-area icon and compact popup window
- Proxmox host online/offline state and uptime
- CPU, memory, and root filesystem usage
- Running/total QEMU virtual machines and LXC containers
- Background refresh every 10 seconds (without freezing the UI)
- HTTPS API token authentication (no password login)
- Optional TLS certificate validation toggle for lab setups

CPU temperature is **not included** in v0.1.0 because the standard Proxmox API does not expose it directly.

## Getting started

Requires Windows 11 and Python 3.11+.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Click the tray icon to show/hide the monitor.

## Proxmox setup

1. In the Proxmox web UI, create a dedicated user and an API token in **Datacenter → Permissions**.
2. Assign only the required *read-only* permissions to access node status and list VMs/containers. Permissions vary by Proxmox version; avoid Administrator privileges and limit their scope to the necessary node and guests.
3. Set the server URL to `https://YOUR-SERVER-IP:8006`.
4. Enter the token ID in the format `user@realm!tokenname` and the API token secret.
5. Keep HTTPS certificate verification enabled if the server has a certificate trusted by Windows. Self-signed lab certificates may require installing the relevant CA certificate or temporarily disabling verification. Never disable verification for untrusted networks.

The app saves URL, token ID, and the TLS validation preference using local QSettings. **It never saves the API token secret**; you will be asked to enter it on startup. Credentials are not sent to any third-party service.

## Roadmap

- [x] Tray icon and dark compact popup
- [x] Read-only API connection
- [x] CPU/RAM/root disk and VM/LXC summaries
- [ ] Secure OS credential storage and reconnection on restart
- [ ] Per-VM status view
- [ ] Optional CPU temperature sensor integration
- [ ] GitHub Actions Windows executable build and installer
- [ ] Multiple nodes and persistent widgets

## License

MIT (see `LICENSE`).
