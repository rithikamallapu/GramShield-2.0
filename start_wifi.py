"""Run a local-only GramShield demo on one private laptop network interface."""

import argparse
import ipaddress
import os
import re
import socket
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NETWORKS = [
    ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
]


def private_ipv4(value):
    try:
        addr = ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return any(addr in net for net in NETWORKS)


def addresses():
    """List locally assigned private addresses without using an internet service."""
    found = []
    try:
        found.extend(
            row[4][0]
            for row in socket.getaddrinfo(
                socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM
            )
        )
    except OSError:
        pass
    if os.name == "nt":
        commands = [["ipconfig"]]
    else:
        commands = [["ip", "-o", "-4", "addr", "show"], ["ifconfig"]]
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, timeout=4, check=True)
        except (OSError, subprocess.SubprocessError):
            continue
        for line in result.stdout.decode(errors="ignore").splitlines():
            if "IPv4" in line or "inet " in line:
                match = re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", line)
                if match:
                    found.append(match.group())
        break
    return list(dict.fromkeys(a for a in found if private_ipv4(a)))


def select_address(requested):
    choices = [requested] if requested else addresses()
    if len(choices) == 1:
        address = choices[0]
    else:
        print("Select the laptop Wi-Fi address on the same network as the phone.")
        for i, address in enumerate(choices, 1):
            print(f"  {i}. {address}")
        address = input(
            "Enter the number or the laptop's private IPv4 address > "
        ).strip()
        if address.isdigit() and 1 <= int(address) <= len(choices):
            address = choices[int(address) - 1]
    if not private_ipv4(address):
        raise SystemExit(
            "Connect to a trusted private Wi-Fi network or hotspot and try again."
        )
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((address, 0))
        except OSError:
            raise SystemExit("That address is not available on this laptop.")
    return address


def interpreter():
    """Use an installed matching environment or bootstrap an isolated project venv."""
    requirements = ROOT / "requirements.txt"
    packages = [
        r.split("==")
        for r in requirements.read_text().splitlines()
        if r.strip() and not r.startswith("#")
    ]
    try:
        if all(metadata.version(name) == version for name, version in packages):
            return sys.executable
    except metadata.PackageNotFoundError:
        pass
    folder = ROOT / ".venv"
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(folder)], check=True)
    code = (
        "import importlib.metadata as m; assert all(m.version(n)==v for n,v in "
        + repr(packages)
        + ")"
    )
    if subprocess.run([str(python), "-c", code], capture_output=True).returncode:
        print(
            "Installing the project requirements in .venv. First setup needs internet access.",
            flush=True,
        )
        subprocess.run(
            [str(python), "-m", "pip", "install", "-r", str(requirements)], check=True
        )
    return str(python)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address", help="Laptop Wi-Fi IPv4 address")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535.")
    print(
        "Use a trusted private network. Other devices on it can reach this demo.",
        flush=True,
    )
    address = select_address(args.address)
    python = interpreter()
    print(
        f"Open http://{address}:{args.port} on the laptop. Keep this window open.",
        flush=True,
    )
    print(
        "Choose Speed Monitoring > Mobile Remote Control > Show QR code. Press Ctrl+C to stop.",
        flush=True,
    )
    subprocess.run(
        [
            python,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address",
            address,
            "--browser.serverAddress",
            address,
            "--server.port",
            str(args.port),
            "--server.headless",
            str(args.no_browser).lower(),
            "--server.fileWatcherType",
            "none",
        ],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"Could not start GramShield. See the message above (exit {exc.returncode})."
        )
