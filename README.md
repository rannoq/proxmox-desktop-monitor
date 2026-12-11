# Proxmox Desktop Monitor

A lightweight Windows 11 system-tray application for monitoring a Proxmox VE node.

> **Status: v0.3.0 development preview.** Windows login/restart, native backdrop and live Proxmox validation remain required before release. GitHub Actions builds an unsigned portable executable and runs automated tests using fixture data.

## Download the Windows EXE

1. Open **[Actions → Build Windows EXE](https://github.com/rannoq/proxmox-desktop-monitor/actions/workflows/build-windows.yml)**.
2. Select the most recent **successful** workflow run.
3. Scroll to **Artifacts** and download **ProxmoxDesktopMonitor-Windows**.
4. Extract the ZIP and run `ProxmoxDesktopMonitor.exe`.

GitHub may ask you to sign in to download artifacts. Artifacts expire after 30 days; new commits produce new builds.

The EXE is portable: **Python is not required on the computer running it**. It is unsigned, so Windows SmartScreen may show a warning. Only run builds you trust. No installer is included yet.

## Features

- Windows notification-area icon and reference-inspired two-column Fluent HUD
- Start with Windows (enabled by default), silent tray launch, single-instance protection
- CPU sparkline, RAM/storage meters, expandable VM and LXC lists, pin and close controls
- Background retry after connection failures, including delayed VPN availability
- Proxmox host online/offline state and uptime
- CPU, memory, and root filesystem usage
- Running/total QEMU virtual machines and LXC containers
- Background refresh every 10 seconds (without freezing the UI)
- HTTPS API token authentication (no password login)
- Optional TLS certificate validation toggle for lab setups
- Optional secure API-token storage in Windows Credential Manager and automatic reconnect on startup

CPU temperature displays **N/A** because the standard Proxmox API does not expose a supported CPU sensor value. Storage represents the node root filesystem, not the VM thin pool. CPU history consists of actual successful polls since the application started. Offline values retain their last successful update timestamp.

## Start with Windows

Extract the executable to a permanent folder before running it (not a temporary ZIP folder). The first launch registers a quoted per-user Run entry; the next Windows login starts the tray icon without a popup. Disable this in Settings or Windows Startup Apps. If you move the executable, open it once from the new location to repair registration. No administrator access is required. Automatic reconnection requires the secure Remember token option; a token not saved to the vault must be entered again after restart.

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
5. Keep HTTPS certificate verification enabled if the server has a certificate trusted by Windows. Self-signed lab certificates may require installing the relevant CA certificate or providing a trusted PEM CA certificate path in Settings. Certificate verification is enabled by default; disabling it is an explicit unsafe lab-only override. Never disable verification for untrusted networks.

The app saves URL, token ID, and the TLS validation preference using local QSettings. When **Remember token securely on this PC** is enabled, the API token secret is stored in Windows Credential Manager using Python keyring. It is not stored in QSettings or the repository. Disabling the option removes that server/token credential from the vault. If remember is disabled, you will be asked for the secret after restarting the app. Credentials are not sent to any third-party service.

## Roadmap

- [x] Tray icon and dark compact popup
- [x] Read-only API connection
- [x] CPU/RAM/root disk and VM/LXC summaries
- [x] GitHub Actions portable Windows EXE build
- [x] Secure OS credential storage and reconnection on restart
- [x] Per-VM and LXC status view
- [x] Per-user Windows startup registration
- [ ] Verify login/restart and sleep/resume on physical Windows 11
- [ ] Verify visual match, DPI scaling, tray positioning and acrylic on real Windows 11
- [ ] Optional CPU temperature sensor integration
- [ ] Signed installer
- [ ] Multiple nodes and persistent widgets

## Verification

The Windows CI workflow runs unit tests and a packaged EXE smoke check using synthetic metrics. It uploads HUD screenshots (online/offline fixtures) separately from the executable. These are rendered by the actual application but are not evidence of live monitoring or native acrylic. See [CHANGELOG.md](CHANGELOG.md) for the manual release checklist.

## License

MIT license planned; dedicated LICENSE file pending.
