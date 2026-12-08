"""LAN: eigene Netze ermitteln."""

from __future__ import annotations

import ipaddress
import re
import subprocess


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def parse_ip_addr(output: str) -> list[ipaddress.IPv4Interface]:
    """Parst `ip -4 -o addr show scope global`."""
    result = []
    for m in re.finditer(r"\binet (\d+\.\d+\.\d+\.\d+/\d+)", output):
        result.append(ipaddress.IPv4Interface(m.group(1)))
    return result


def local_interfaces() -> list[ipaddress.IPv4Interface]:
    return parse_ip_addr(_run(["ip", "-4", "-o", "addr", "show", "scope", "global"]))
