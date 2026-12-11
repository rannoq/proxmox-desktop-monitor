# Release and repository setup

## Release acceptance

- [x] v0.3.0 code merged; main Windows CI passed.
- Inspect actual screenshots: no missing glyphs, clipping or visual regressions.
- Test Windows reboot/login, startup disable, single instance, sleep/resume, DPI and multi-monitor placement.
- Test live read-only API connectivity and Tailscale recovery. Use no production secrets in CI.
- Review CHANGELOG.md and version in src/proxmox_monitor/__init__.py.
- Confirm the EXE is unsigned and disclose that in release notes.

## Publish from GitHub Actions

After acceptance and merge, open **Actions → Publish Windows release → Run workflow**, select main, enter the exact app version (e.g. v0.3.0) and the confirmation phrase. The workflow tests and builds the exact commit, generates SHA-256, and creates a **draft** GitHub release containing the portable EXE, checksum and HUD fixture screenshots. Review all assets and release notes before manually publishing. No public release is created on PR builds.

## GitHub Pages

In repository **Settings → Pages**, select **Deploy from a branch**, branch **main**, folder **/docs**, and save. Pages deployment succeeded. Published URL: https://rannoq.github.io/proxmox-desktop-monitor/ . The static site does not require JavaScript or a build step.

## Preview screenshots

The Publish HUD preview workflow archives the reviewed fixture screenshot from a successful main Windows CI run. For future updates, inspect the HUD artifact before dispatching the workflow with its run ID. It commits only the screenshot to the repository; no application or server configuration is changed.

## Repository About

Suggested description: Lightweight Windows 11 system-tray monitor for Proxmox VE.

Suggested topics: proxmox, proxmox-ve, homelab, windows, windows-11, system-tray, monitoring, pyside6, python, desktop-app.

Set the website to the Pages URL once the site is deployed. In Settings → Security, enable private vulnerability reporting if available.
