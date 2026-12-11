# Security policy

This project is in early development. Use the latest published version or a reviewed development build; older previews are not guaranteed to receive fixes.

## Reporting vulnerabilities

Do not open a public issue containing credentials, exploit details or private server information. Contact the repository maintainer through GitHub privately; if private vulnerability reporting is enabled, use the repository's Security tab. Include the affected version, a minimal reproduction, impact and suggested mitigation. Never include a real API token, private key or password. There is no guaranteed response time.

## Safe configuration

- Use a dedicated read-only Proxmox API token with least privilege.
- Keep TLS certificate verification enabled and trust the correct CA.
- Store secrets only in the OS credential vault, never source code or screenshots.
- Use an existing VPN for remote access rather than exposing the Proxmox API publicly.
- Rotate any accidentally disclosed token promptly.
- Verify release checksums and download from the project's own GitHub repository.

The monitor does not need write access to Proxmox. Do not grant it root or Administrator privileges.
