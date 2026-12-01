# Proxmox Desktop Monitor

A lightweight Windows 11 system-tray application for monitoring a Proxmox VE node.

> **Status: early development (v0.2.0)**. An experimental Windows executable is generated automatically by GitHub Actions. It is not yet a full installer and has not been tested against a live Proxmox host.

## Download the Windows EXE

1. Open **[Actions → Build Windows EXE](https://github.com/rannoq/proxmox-desktop-monitor/actions/workflows/build-windows.yml)**.
2. Select the most recent **successful** workflow run.
3. Scroll to **Artifacts** and download **ProxmoxDesktopMonitor-Windows**.
4. Extract the ZIP and run `ProxmoxDesktopMonitor.exe`.

GitHub may ask you to sign in to download artifacts. Artifacts expire after 30 days; new commits produce new builds.

The EXE is portable: **Python is not required on the computer running it**. It is unsigned, so Windows SmartScreen may show a warning. Only run builds you trust. No installer is included yet.

## Features

- Windows notification-area icon and compact popup window
- Proxmox host online/offline state and uptime
- CPU, memory, and root filesystem usage
- Running/total QEMU virtual machines and LXC containers
- Background refresh every 10 seconds (without freezing the UI)
- HTTPS API token authentication (no password login)
- Optional TLS certificate validation toggle for lab setups
- Optional secure API-token storage in Windows Credential Manager and automatic reconnect on startup

CPU temperature is **not included** in v0.1.0 because the standard Proxmox API does not expose it directly.

## Run from source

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

The app saves URL, token ID, and the TLS validation preference using local QSettings. When **Remember token securely on this PC** is enabled, the API token secret is stored in Windows Credential Manager using Python keyring. It is not stored in QSettings or the repository. Disabling the option removes that server/token credential from the vault. If remember is disabled, you will be asked for the secret after restarting the app. Credentials are not sent to any third-party service.

## Roadmap

- [x] Tray icon and dark compact popup
- [x] Read-only API connection
- [x] CPU/RAM/root disk and VM/LXC summaries
- [x] GitHub Actions portable Windows EXE build
- [x] Secure OS credential storage and reconnection on restart
- [ ] Per-VM status view
- [ ] Optional CPU temperature sensor integration
- [ ] Signed installer
- [ ] Multiple nodes and persistent widgets

## License

MIT license planned; dedicated LICENSE file pending.
