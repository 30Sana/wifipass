#!/usr/bin/env python3
"""
wifipass - Instantly reveal saved WiFi passwords from your terminal.
Supports macOS, Windows, and Linux. Zero dependencies beyond optional extras.
"""

import sys
import os
import platform
import subprocess
import json
import csv
import argparse
import re

# Optional dependencies
try:
    import pyperclip
    HAS_CLIPBOARD = True
except ImportError:
    HAS_CLIPBOARD = False

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    # Stub out colorama so the rest of the code works
    class _Stub:
        def __getattr__(self, _):
            return ""
    Fore = _Stub()
    Style = _Stub()


# ── helpers ──────────────────────────────────────────────────────────────────

def _run(cmd, *, encoding="utf-8", errors="replace", shell=False):
    """Run a shell command and return stdout as a string, or None on error."""
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=shell,
            encoding=encoding,
            errors=errors,
        )
        return result.stdout
    except FileNotFoundError:
        return None
    except PermissionError:
        return None


def mask(password):
    return "•" * 8 if password else "(none)"



# ── OS-specific fetchers ──────────────────────────────────────────────────────

def get_networks_windows():
    """Return list of (network_name, password) tuples on Windows."""
    output = _run(["netsh", "wlan", "show", "profiles"])
    if output is None:
        print(f"{Fore.RED}Error: Could not run 'netsh'. Are you on Windows?{Style.RESET_ALL}")
        sys.exit(1)

    networks = re.findall(r"All User Profile\s*:\s*(.+)", output)
    results = []
    for name in networks:
        name = name.strip()
        detail = _run(["netsh", "wlan", "show", "profile", f"name={name}", "key=clear"])
        password = None
        if detail:
            match = re.search(r"Key Content\s*:\s*(.+)", detail)
            if match:
                password = match.group(1).strip()
        results.append((name, password))
    return results


def get_networks_macos():
    """Return list of (network_name, password) tuples on macOS."""
    # Try all common interfaces
    interfaces = ["en0", "en1", "en2"]
    networks = []
    for iface in interfaces:
        output = _run(["networksetup", "-listpreferredwirelessnetworks", iface])
        if output and "Error" not in output and "not supported" not in output:
            lines = output.strip().splitlines()
            # First line is a header
            for line in lines[1:]:
                name = line.strip()
                if name:
                    networks.append(name)
            break

    if not networks:
        print(
            f"{Fore.YELLOW}No preferred networks found. "
            f"Try running as an admin if you expect results.{Style.RESET_ALL}"
        )
        return []

    results = []
    for name in networks:
        pw_output = _run(["security", "find-generic-password", "-wa", name])
        password = None
        if pw_output:
            pw = pw_output.strip()
            # 'security' returns an empty line or just a newline when no password
            if pw and pw != "":
                password = pw
        results.append((name, password))
    return results


def get_networks_linux():
    """Return list of (network_name, password) tuples on Linux (NetworkManager)."""
    dirs = [
        "/etc/NetworkManager/system-connections",
    ]
    results = []
    found_dir = False

    for conn_dir in dirs:
        if not os.path.isdir(conn_dir):
            continue
        found_dir = True
        try:
            files = os.listdir(conn_dir)
        except PermissionError:
            print(
                f"{Fore.RED}Permission denied reading {conn_dir}. "
                f"Try running with sudo.{Style.RESET_ALL}"
            )
            sys.exit(1)

        for fname in files:
            fpath = os.path.join(conn_dir, fname)
            try:
                with open(fpath, "r", errors="replace") as f:
                    content = f.read()
            except PermissionError:
                continue
            except IsADirectoryError:
                continue

            # Extract SSID
            ssid_match = re.search(r"^ssid\s*=\s*(.+)$", content, re.MULTILINE)
            if not ssid_match:
                continue
            name = ssid_match.group(1).strip()

            # Extract PSK
            psk_match = re.search(r"^psk\s*=\s*(.+)$", content, re.MULTILINE)
            password = psk_match.group(1).strip() if psk_match else None

            results.append((name, password))

    if not found_dir:
        print(
            f"{Fore.RED}NetworkManager config directory not found. "
            f"Only NetworkManager-based systems are supported on Linux.{Style.RESET_ALL}"
        )
        sys.exit(1)

    return results


def get_networks():
    system = platform.system()
    if system == "Windows":
        return get_networks_windows()
    elif system == "Darwin":
        return get_networks_macos()
    elif system == "Linux":
        return get_networks_linux()
    else:
        print(f"{Fore.RED}Unsupported OS: {system}{Style.RESET_ALL}")
        sys.exit(1)


# ── display ───────────────────────────────────────────────────────────────────

def print_table(networks, show_passwords):
    if not networks:
        print(f"{Fore.YELLOW}No saved WiFi networks found.{Style.RESET_ALL}")
        return

    col1 = max(len("Network"), max(len(n) for n, _ in networks))
    col2 = max(len("Password"), 16)

    border_top    = f"┌{'─' * (col1 + 2)}┬{'─' * (col2 + 2)}┐"
    border_header = f"├{'─' * (col1 + 2)}┼{'─' * (col2 + 2)}┤"
    border_bottom = f"└{'─' * (col1 + 2)}┴{'─' * (col2 + 2)}┘"
    row_fmt       = "│ {:<{w1}} │ {:<{w2}} │"

    print(border_top)
    print(row_fmt.format("Network", "Password", w1=col1, w2=col2))
    print(border_header)

    for name, password in networks:
        if show_passwords:
            display_pw = password if password else "(none)"
            color = Fore.GREEN if password else Fore.RED
        else:
            display_pw = mask(password) if password else "(none)"
            color = Fore.GREEN if password else Fore.RED

        print(
            "│ "
            + f"{color}{name:<{col1}}{Style.RESET_ALL}"
            + " │ "
            + f"{color}{display_pw:<{col2}}{Style.RESET_ALL}"
            + " │"
        )

    print(border_bottom)

    if not show_passwords:
        print(f"\n{Style.DIM}Use --show to reveal passwords{Style.RESET_ALL}")


# ── export ────────────────────────────────────────────────────────────────────

def export_networks(networks, path):
    _, ext = os.path.splitext(path.lower())
    data = [{"network": n, "password": p or ""} for n, p in networks]

    if ext == ".json":
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    elif ext == ".csv":
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["network", "password"])
            writer.writeheader()
            writer.writerows(data)
    else:
        print(f"{Fore.RED}Unsupported export format '{ext}'. Use .json or .csv{Style.RESET_ALL}")
        sys.exit(1)

    print(f"{Fore.GREEN}Exported {len(networks)} network(s) to {path}{Style.RESET_ALL}")


# ── clipboard ─────────────────────────────────────────────────────────────────

def copy_password(networks, target):
    match = next(
        ((n, p) for n, p in networks if n.lower() == target.lower()), None
    )
    if match is None:
        print(f"{Fore.RED}Network '{target}' not found in saved profiles.{Style.RESET_ALL}")
        sys.exit(1)

    name, password = match
    if not password:
        print(f"{Fore.YELLOW}'{name}' has no saved password (open network).{Style.RESET_ALL}")
        sys.exit(0)

    if not HAS_CLIPBOARD:
        print(
            f"{Fore.RED}pyperclip is not installed. "
            f"Run: pip install pyperclip{Style.RESET_ALL}"
        )
        sys.exit(1)

    pyperclip.copy(password)
    print(f"{Fore.GREEN}Password for '{name}' copied to clipboard.{Style.RESET_ALL}")


# ── main ──────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        prog="wifipass",
        description="Instantly reveal saved WiFi passwords from your terminal.",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Reveal passwords (default: masked)",
    )
    parser.add_argument(
        "--search",
        metavar="TERM",
        help="Filter networks by name (case-insensitive)",
    )
    parser.add_argument(
        "--copy",
        metavar="NETWORK",
        help="Copy the password of NETWORK to the clipboard",
    )
    parser.add_argument(
        "--export",
        metavar="FILE",
        help="Export results to FILE (.json or .csv)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    networks = get_networks()

    if args.search:
        term = args.search.lower()
        networks = [(n, p) for n, p in networks if term in n.lower()]
        if not networks:
            print(f"{Fore.YELLOW}No networks matching '{args.search}' found.{Style.RESET_ALL}")
            sys.exit(0)

    if args.copy:
        copy_password(networks, args.copy)
        sys.exit(0)

    if args.export:
        export_networks(networks, args.export)
        sys.exit(0)

    print_table(networks, show_passwords=args.show)


if __name__ == "__main__":
    main()
