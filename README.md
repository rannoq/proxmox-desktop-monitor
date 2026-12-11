<div align="center">

<img src="docs/assets/logo.svg" alt="Proxmox Desktop Monitor logo" width="84" height="84">

# Proxmox Desktop Monitor

**Your homelab at a glance.**

A lightweight Windows 11 system-tray monitor for Proxmox VE.

[![Windows build](https://github.com/rannoq/proxmox-desktop-monitor/actions/workflows/build-windows.yml/badge.svg?branch=main)](https://github.com/rannoq/proxmox-desktop-monitor/actions/workflows/build-windows.yml)
![Windows 11](https://img.shields.io/badge/Windows-11-0078D4)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)
[![Releases](https://img.shields.io/github/v/release/rannoq/proxmox-desktop-monitor?include_prereleases&label=release)](https://github.com/rannoq/proxmox-desktop-monitor/releases)

[Website](https://rannoq.github.io/proxmox-desktop-monitor/) · [Downloads](#download) · [Features](#features) · [Setup](#setup) · [Roadmap](ROADMAP.md) · [Report a bug](https://github.com/rannoq/proxmox-desktop-monitor/issues/new/choose)

</div>

## Project status

**v0.3.0 development preview.** The new HUD and Windows startup update is merged into main. Windows source tests, EXE packaging and the packaged smoke test passed on the merged commit. Real Windows login/restart, native desktop visual acceptance and live Proxmox connectivity remain required before a stable release. See the [changelog](CHANGELOG.md).

## Download

| Channel | Location |
| --- | --- |
| Published releases | [GitHub Releases](https://github.com/rannoq/proxmox-desktop-monitor/releases) — no stable release published yet |
| Development builds | [Build Windows EXE](https://github.com/rannoq/proxmox-desktop-monitor/actions/workflows/build-windows.yml) |
| v0.3.0 tested preview | [Download Windows artifact](https://github.com/rannoq/proxmox-desktop-monitor/actions/runs/48895664631#artifacts) |

For a development build, choose a successful run and download the **ProxmoxDesktopMonitor-Windows** artifact. Extract the ZIP to a permanent folder and run the EXE. GitHub may require sign-in; artifacts expire after 30 days. The portable EXE needs no installed Python, but is unsigned and may trigger SmartScreen. Only run builds you trust.

## Features

| Original features | Added in v0.3.0 preview |
| --- | --- |
| Tray icon and dark popup | Two-column Fluent-inspired HUD |
| Node status, uptime, CPU, RAM and root filesystem | CPU sparkline, cyan RAM and purple storage meters |
| Running/total VM and LXC counts | Expandable guest lists |
| Background polling every 10 seconds | Windows startup and single-instance protection |
| Secure Windows Credential Manager storage | Tray-only startup, network recovery and custom CA support |

The standard Proxmox API does not expose a supported CPU temperature reading; the new HUD displays N/A rather than inventing a value. Storage currently represents the node root filesystem, not the VM storage pool.

### HUD preview

The new interface uses the application's own vector icons and a compact card layout. The packaged Windows smoke test renders the actual HUD with synthetic data. The earlier font issue has been corrected and the latest screenshot has been inspected. This is not a live-server or physical-desktop test.

[View or download the HUD screenshots and smoke-test results](https://github.com/rannoq/proxmox-desktop-monitor/actions/runs/48895664631#artifacts).

![HUD preview with synthetic test data](docs/assets/hud-online.png)

The preview is archived by the GitHub Actions workflow. If the image is not yet available, use the CI artifact above.

## Setup

1. In Proxmox VE, create a dedicated API user and token in **Datacenter → Permissions**.
2. Grant only the read-only permissions needed for node status and VM/LXC listing. Do not grant Administrator privileges.
3. Open the monitor's settings and enter an HTTPS server URL (for example, https://proxmox.example.invalid:8006), the token ID in the form user@realm!tokenname and the secret.
4. Enable **Remember token securely on this PC** to persist the secret in Windows Credential Manager.
5. Keep HTTPS verification enabled. For self-signed lab certificates, trust the appropriate CA; the v0.3.0 update adds an optional PEM CA path. Never disable verification on an untrusted network.

No inbound port forwarding or server modification is required. An existing VPN such as Tailscale can provide remote network connectivity.

### Windows startup (v0.3.0)

Keep the portable EXE in a permanent folder. **Start with Windows** is enabled by default on first launch and starts the app in the tray after login. If the file moves, launch it once from its new location. Disable automatic startup in the app settings. Remembering the token is required for unattended reconnection.

## Run from source

Requires Python 3.11+ and Windows 11.

~~~powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
~~~

For v0.3.0, run the automated tests with:

~~~powershell
python -m unittest discover -s tests -v
~~~

## Project information

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT License](LICENSE) · [Release guide](docs/RELEASING.md)

Independent community project; not affiliated with or endorsed by Proxmox Server Solutions GmbH. Proxmox is a trademark of its respective owner.
