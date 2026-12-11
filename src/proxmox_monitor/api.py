"""Read-only Proxmox VE REST API client."""
from __future__ import annotations

from urllib.parse import urlparse
import requests


class ProxmoxAPI:
    def __init__(self, base_url: str, token_id: str, token_secret: str, *, verify_tls: bool | str = True):
        base_url = base_url.strip().rstrip('/')
        parsed = urlparse(base_url)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
            raise ValueError('Enter an HTTPS Proxmox URL, e.g. https://192.168.1.10:8006')
        if not token_id or not token_secret:
            raise ValueError('API token ID and secret are required')
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'Authorization': f'PVEAPIToken={token_id}={token_secret}'})
        self.verify_tls = verify_tls

    def get(self, endpoint: str):
        response = self.session.get(
            f'{self.base_url}/api2/json/{endpoint.lstrip("/")}',
            timeout=(4, 8),
            allow_redirects=False,
            verify=self.verify_tls,
        )
        if 300 <= response.status_code < 400:
            raise RuntimeError('Unexpected API redirect. Check the server URL.')
        response.raise_for_status()
        return response.json()['data']

    def snapshot(self):
        nodes = self.get('nodes')
        if not nodes:
            raise RuntimeError('No nodes found. Check API token permissions.')
        node_name = nodes[0]['node']
        status = self.get(f'nodes/{node_name}/status')
        vms = self.get(f'nodes/{node_name}/qemu')
        containers = self.get(f'nodes/{node_name}/lxc')
        memory = status.get('memory', {})
        rootfs = status.get('rootfs', {})
        return {
            'name': node_name,
            'hostname': urlparse(self.base_url).hostname,
            # Standard Proxmox node status does not expose CPU temperature.
            'temperature': None,
            'vms': [{'id': vm['vmid'], 'name': vm.get('name') or f"VM {vm['vmid']}", 'status': vm.get('status', 'unknown')} for vm in vms],
            'lxc': [{'id': ct['vmid'], 'name': ct.get('name') or f"CT {ct['vmid']}", 'status': ct.get('status', 'unknown')} for ct in containers],
            'cpu': round(float(status.get('cpu', 0)) * 100, 1),
            'ram_used': memory.get('used', 0),
            'ram_total': memory.get('total', 0),
            'disk_used': rootfs.get('used', 0),
            'disk_total': rootfs.get('total', 0),
            'uptime': status.get('uptime', 0),
            'vms_running': sum(vm.get('status') == 'running' for vm in vms),
            'vms_total': len(vms),
            'lxc_running': sum(ct.get('status') == 'running' for ct in containers),
            'lxc_total': len(containers),
        }
