# Changelog

## v0.3.0 — development preview

- Per-user Windows Run registration, enabled on first launch, silent tray startup, single-instance lock.
- Retained QSettings and OS credential vault integration; added trusted PEM CA support.
- Reference-inspired Fluent HUD with two-column cards, CPU sparkline, RAM/storage meters, temperature N/A, expandable VM/LXC groups, status, pin, settings and refresh.
- Background retries and stale-result rejection; last successful timestamp stays visible offline.
- Windows CI unit tests and packaged EXE smoke check with fixture screenshots.

### Release acceptance checklist

- [ ] Inspect fixture screenshots against the requested visual reference.
- [ ] Verify actual Windows 11 login after reboot, tray-only startup, disabling startup, and duplicate launches.
- [ ] Verify secure credential persistence, sleep/resume and network/Tailscale recovery on a real Windows machine with an authorized read-only Proxmox account.
- [ ] Compare live desktop HUD against the reference at 100%, 125%, 150% scaling and on multiple monitors; check DWM acrylic and tray positioning.
- [ ] Confirm unsigned portable EXE starts outside CI without errors.

CI smoke screenshots are not native desktop captures. No real CPU temperature is reported by the standard API.

## v0.2.0

- Secure token storage in Windows Credential Manager and connection restoration.
