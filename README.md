# wifipass

> Instantly reveal saved WiFi passwords from your terminal.

A zero-dependency* CLI tool that lists every saved WiFi network on your machine alongside its password — in a clean, colour-coded table. Works on macOS, Windows, and Linux with a single Python file.

---

## Supported platforms

| OS      | Status | Method used |
|---------|--------|-------------|
| macOS   | ✅     | `security` keychain + `networksetup` |
| Windows | ✅     | `netsh wlan` |
| Linux   | ✅     | NetworkManager `/etc/NetworkManager/system-connections/` |

---

## Install

No installation needed. Just grab the script:

```bash
# clone the repo
git clone https://github.com/your-username/wifipass.git
cd wifipass

# (optional) install the two soft dependencies for colours + clipboard
pip install -r requirements.txt
```

> `pyperclip` and `colorama` are **optional**. The tool works without them — you just won't get colours or clipboard support.

---

## Usage

```
python wifipass.py [options]
```

| Flag | Description |
|------|-------------|
| *(none)* | List all saved networks with passwords masked |
| `--show` | Unmask and display all passwords in plain text |
| `--search TERM` | Filter networks whose name contains TERM (case-insensitive) |
| `--copy NETWORK` | Copy the password of NETWORK to your clipboard |
| `--export FILE` | Export all results to a `.json` or `.csv` file |

### Examples

```bash
# Show all networks (passwords masked)
python wifipass.py

# Reveal passwords in plain text
python wifipass.py --show

# Find networks with "home" in the name
python wifipass.py --search "home"

# Copy a specific network's password to clipboard
python wifipass.py --copy "MyHomeWifi"

# Export everything to JSON
python wifipass.py --export passwords.json

# Export to CSV
python wifipass.py --export passwords.csv
```

---

## Output

```
┌─────────────────────┬──────────────────┐
│ Network             │ Password         │
├─────────────────────┼──────────────────┤
│ HomeNetwork         │ ••••••••         │
│ iPhone Hotspot      │ ••••••••         │
│ CoffeeShop_Free     │ (none)           │
└─────────────────────┴──────────────────┘

Use --show to reveal passwords
```

Networks with a saved password are shown in **green**; open networks in **red**.

---

## Platform notes

### macOS
The OS will show a **keychain access dialog** asking for permission — that is completely normal and expected. You may need to click "Allow" (or enter your macOS login password) for each network queried.

### Windows
Run your terminal (PowerShell or CMD) as **Administrator** for best results.

### Linux
NetworkManager stores credentials in `/etc/NetworkManager/system-connections/`, which is root-owned. Run with `sudo`:

```bash
sudo python wifipass.py
```

---

## Requirements

- Python **3.7+**
- `pyperclip` — clipboard support (`--copy` flag) *(optional)*
- `colorama` — coloured output, Windows ANSI compat *(optional)*

---

## Disclaimer

> **For use on your own machine only.**
> Only run this tool on devices you own or have explicit permission to inspect. Extracting passwords from a device you do not own may be illegal.

---

## License

MIT
