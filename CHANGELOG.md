# Changelog

## Unreleased — v0.3.0 development

- New compact two-column Fluent-inspired HUD, real CPU samples, RAM and storage meters, and expandable VM/LXC lists.
- Per-user Windows startup registration, silent tray launch, single-instance protection, and background connection retries.
- Retained secure credential storage; optional PEM CA verification.
- Automated Windows unit tests and packaged EXE smoke tests.
- Repository branding, documentation, issue templates and release preparation.

The update is merged into main. [Windows CI](https://github.com/rannoq/proxmox-desktop-monitor/actions/runs/48895664631) passed source tests, EXE packaging and the packaged HUD smoke test. The earlier missing-font issue was corrected; the fixture screenshot is readable. Real Windows restart/login, live Proxmox, Tailscale recovery and native desktop visual acceptance remain pending. See [PR #1](https://github.com/rannoq/proxmox-desktop-monitor/pull/1) and [release checklist](docs/RELEASING.md).

## v0.2.0

- Secure API token storage with Windows Credential Manager.
- Restore saved connection settings after relaunch.

## v0.1.0

- Initial tray monitor, node metrics, guest counts and portable Windows build.
