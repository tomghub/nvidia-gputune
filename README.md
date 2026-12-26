# nvidia-gputune
Simple python CLI tool for Linux to monitor and tune NVIDIA GPUs (clocks, offsets, fan speed, power) via NVML.
It has **zero external Python dependencies** and works reliably on both **X11** and **Wayland**.

Designed for quick power limiting, clock locking, core clock offsets (e.g. for indirect undervolting), and checking current GPU temperature and fan speed.
Originally written for Batocera, where curve-based undervolting is unavailable.

---

## Features

- **Set fixed fan or fan speed curve**
- **Zero-fan speed is working with fan speed curve**
- **Set power limit** (in Watts)
- **Lock GPU clock range** (`MIN` / `MAX` in MHz)
- **Set core and memory clock offset** (positive or negative in MHz)
- **Status check** (current power limit, stock default limit, offset, temperature in °C, fan speed in %)
- **One-command reset** back to factory defaults
- **No external dependencies** – uses only the Python standard library
- **Non-blocking CLI** – applies power limits, clock locks, offsets, and fixed fan speeds immediately and returns to the shell (only `--fan-curve` runs continuously in the background)
- **X11 & Wayland support** – uses NVML directly, so no `nvidia-settings` or Xorg `Coolbits` configuration is needed
- **Batocera & standard Linux support** – works with `systemd` on desktop Linux and includes a dedicated Batocera service script (`batocera.conf` integration)

---

## Requirements

- Linux with the **proprietary Nvidia driver** installed (providing `libnvidia-ml.so.1`)
- **Python 3**
- `sudo` / root privileges to modify power limits, clocks, and offsets *(status queries work without `sudo`)*

---

## Compatibility & Support Matrix

`nv-gputune` requires an active **proprietary / open NVIDIA driver** (`nouveau` is not supported because it does not implement NVML).

| Feature / Flag | Kepler (`GTX 6xx/7xx`)<br>Legacy `470.x` | Maxwell (`GTX 750/9xx`)<br>Driver `535+` | Pascal (`GTX 10xx`)<br>Driver `535+` | Turing & newer (`GTX 16xx / RTX 20xx–50xx`)<br>Driver `535+` |
| :--- | :---: | :---: | :---: | :---: |
| Status & Sensors (`-s`) | ✅ | ✅ | ✅ | ✅ |
| Reset to Defaults (`-r`) | ✅ | ✅ | ✅ | ✅ |
| Power Limit (`-p`) | ⚠️ | ⚠️ | ✅ | ✅ |
| Fan Speed & Curve (`-f`, `--fan-curve`) | ❌ | ✅ | ✅ | ✅ |
| Core & Memory Offset (`-o`, `-m`) | ❌ | ❌ | ✅ | ✅ |
| Locked Clocks (`-c`) | ❌ | ❌ | ❌ | ✅ |

**Legend:** ✅ Supported · ⚠️ Depends on card/VBIOS · ❌ Not supported

### Notes
* **Legacy Drivers (`390.x` / `470.x`):** Monitoring (`-s`), reset (`-r`), and power limits (`-p`, if unlocked) work. Fan control (`515+`), clock offsets (`515+`/`520+`), and locked clocks are unavailable.
* **Power Limit (`-p`):** Entry-level cards without external power connectors (e.g. GT 710/730, some GTX 750s) and many **laptop GPUs** lock power limits in VBIOS and return `Not Supported`.
* **Laptop / Optimus GPUs:** Fan control (`-f`, `--fan-curve`) is usually controlled by the laptop's EC firmware and not exposed via NVML.
* **Locked Clocks (`-c`):** Hardware support starts with Volta / Turing (`GTX 16xx` / `RTX 20xx` and newer).
* **Memory Offset (`-m`):** NVML uses the effective memory clock rate (e.g. `+1000` in `nv-gputune` corresponds to `+500 MHz` in tools like Afterburner).

---

## Installation

Clone the repository or download `nv-gputune.py` and make it executable:

```bash
chmod +x nv-gputune.py
```

---

## Options

| Option | Short | Description |
| :--- | :--- | :--- |
| `--gpu INDEX` | `-g` | Select GPU index (default: `0`) |
| `--power WATTS` | `-p` | Set power limit in Watts (e.g. `100`) |
| `--clocks MIN MAX` | `-c` | Lock min/max GPU clock range in MHz (e.g. `300 1860`) |
| `--offset MHZ` | `-o` | Set core clock offset in MHz (e.g. `100` or `-50`) |
| `--mem-offset MHZ` | `-m` | Set memory clock offset in MHz (e.g. `500` or `-200`) |
| `--fan SPEED` | `-f` | Set fixed fan speed in % (default: unchanged / auto; use `--reset` to restore auto) |
| `--fan-curve PAIRS` | | Run continuous fan curve with `TEMP:SPEED` pairs, e.g. `59:0,60:30,70:45,80:75,90:100` (`0` = auto / Zero-RPM; default: disabled) |
| `--interval SEC` | | Polling interval in seconds for `--fan-curve` (default: `2.0`) |
| `--reset` | `-r` | Reset power limit, clock locks, offset, and fan control to factory defaults |
| `--status` | `-s` | Show current load, clocks, offset, power, temperature, fan speed, and active fan curve |
| `--help` | `-h` | Show help message |

---

## Examples

***1. Apply an efficiency / undervolting profile***

Caps the power limit at 100 W, locks the max boost clock to 1860 MHz (allowing idle downclocking to 300 MHz), and shifts the voltage-frequency curve up by +100 MHz:

```bash
sudo ./nv-gputune.py --power 100 --clocks 300 1860 --offset 100
```

Short form with immediate status check:

```bash
sudo ./nv-gputune.py -p 100 -c 300 1860 -o 100 -s
```

***2. Custom fan curve (with Zero-RPM mode)***

Keep automatic Zero-RPM mode active up to 59 °C, then start a custom fan curve at 60 °C:

```bash
sudo ./nv-gputune.py --fan-curve 59:0,60:30,70:45,80:75,90:100
```

Note: A speed of `0` (e.g. `59:0`) returns control to the GPU's automatic VBIOS curve up to 59 °C, allowing native Zero-RPM mode to keep the fans stopped (if supported by your card). Values between points are linearly interpolated (with a 2 °C cooldown hysteresis).
Because `--fan-curve` runs continuously in the foreground, pressing `Ctrl+C` exits the script and restores automatic fan control. For permanent background operation, run it as a service (see the systemd / Batocera sections below).

***3. Check current status (no sudo required)***

```bash
./nv-gputune.py -s
```

Example output:

```Text
=== GPU 0: NVIDIA GeForce GTX 1660 SUPER ===
Load        : 4 % (Mem-Ctrl: 5 %) | P-State: P8
GPU-Clock   : 300 MHz (Max: 2235 MHz) | VRAM-Clock: 405 MHz (Max: 7001 MHz)
Core-Offset : +100 MHz
Power       : 9.8 W / Limit: 100.0 W (Standard: 130.0 W, Range: 70–140 W)
Temperature : 37 °C | Fan-speed: 0 % (Fans: 1, Range: 0–100 %)
Fan-curve   : active (54:0,55:30,70:45,80:65,90:100) [batocera.conf: 59:0,60:30,70:45,80:65,90:100 -> restart service]
```
**Note:** `--status` shows the GPU's hardware max clock, not the clock limit set via `--clocks` (NVML does not provide an API to query locked clocks).

---

***4. Reset to factory defaults***

```bash
sudo ./nv-gputune.py --reset
```

---

## Persistence Across Reboots (systemd)

Settings applied through NVML remain active until the next reboot and are automatically reset by the driver on restart.
To apply your tuning profile automatically at boot, you can create a simple systemd service:

```Ini
# /etc/systemd/system/nv-gputune.service
[Unit]
Description=Nvidia GPU Tuning
After=multi-user.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 -u /path/to/nv-gputune.py -p 100 -c 300 1860 -o 100 --fan-curve 59:0,60:30,70:45,80:75,90:100
RemainAfterExit=yes
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```Bash
sudo systemctl enable --now nv-gputune.service
```

---

## Batocera

Batocera uses a read-only root filesystem across most of the OS, so persistent user scripts and services live under `/userdata`. Download both `nv-gputune.py` and the `nv_gputune` service script from this repository: place `nv-gputune.py` under `/userdata/system/add-ons/` and `nv_gputune` in `/userdata/system/services/` (keep the exact filename without `.sh` or hyphens). On start, the service script creates a symlink in `/usr/bin`, so `nv-gputune` can be run from anywhere without a full path. Because of the service script, at least Batocera 38 or higher is required.

Quick Installation:
curl -fsSL  https://raw.githubusercontent.com/tomghub/nvidia-gputune/main/batocera.sh | sh

***1. Download both files:***

```bash
mkdir -p /userdata/system/add-ons /userdata/system/services
curl -fsSL -o /userdata/system/add-ons/nv-gputune.py https://raw.githubusercontent.com/tomghub/nvidia-gputune/main/nv-gputune.py
curl -fsSL -o /userdata/system/services/nv_gputune https://raw.githubusercontent.com/tomghub/nvidia-gputune/main/nv_gputune
```

***2. Make both files executable:***

```bash
chmod +x /userdata/system/add-ons/nv-gputune.py
chmod +x /userdata/system/services/nv_gputune
```

***3. Configure your desired values in /userdata/system/batocera.conf (by default, nothing is modified unless set here):***

```Ini
nv_gputune.gpu=1660 SUPER
nv_gputune.power=100
nv_gputune.min_clock=300
nv_gputune.max_clock=1860
nv_gputune.offset=100
nv_gputune.fan_curve=59:0,60:30,70:45,80:75,90:100
```
The `nv_gputune.gpu` parameter is optional and acts as a filter. Settings will be applied only, if specified gpu model is detected in your system.

***4. Enable and start the service (or toggle nv_gputune in EmulationStation under Main Menu → System Settings → Services):***

```Bash
batocera-services enable nv_gputune
batocera-services start nv_gputune
```

---

## Disclaimer

Modifying power limits, clock speeds, and clock offsets is done at your own risk. Excessive offsets may cause rendering artifacts or driver/system crashes; in that case, rebooting or running --reset will restore stock behavior.
