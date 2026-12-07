# nvidia-gputune
Simple CLI tool for Linux to monitor and tune NVIDIA GPUs (clocks, offsets, fan speed, power) via NVML.

A lightweight Python CLI script to tune and monitor Nvidia GPUs on Linux directly via **NVML** (`libnvidia-ml.so.1`).  
It has **zero external Python dependencies** and works reliably on both **X11** and **Wayland**.

Designed for quick power limiting, clock locking, core clock offsets (e.g. for indirect undervolting), and checking current GPU temperature and fan speed.
Originally written for Batocera, where curve-based undervolting is unavailable.

---

## Features

- **Set power limit** (in Watts)
- **Lock GPU clock range** (`MIN` / `MAX` in MHz)
- **Set core clock offset** (positive or negative in MHz)
- **Status check** (current power limit, stock default limit, offset, temperature in °C, fan speed in %)
- **One-command reset** back to factory defaults
- **No external dependencies** – uses only the Python standard library (`argparse`, `ctypes`, `sys`)

---

## Requirements

- Linux with the **proprietary Nvidia driver** installed (providing `libnvidia-ml.so.1`)
- **Python 3**
- `sudo` / root privileges to modify power limits, clocks, and offsets *(status queries work without `sudo`)*

---

## Installation

Clone the repository or download `gpu_tune.py` and make it executable:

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
| `--reset` | `-r` | Reset power limit, clock locks, and offset to factory defaults |
| `--status` | `-s` | Show current limits, offset, temperature, and fan speed |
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

***2. Change a single setting***

Lower only the power limit to 90 W:

```bash
sudo ./nv-gputune.py -p 90
```

***3. Check current status (no sudo required)***

```bash
./nv-gputune.py -s
```

Example output:

```Text
GPU 0 Status | Powerlimit: 100.0 W (Standard: 130.0 W) | Offset: +100 MHz | Temp: 64 °C | Lüfter: 41 %
```

Monitor live every second:

```bash
watch -n 1 ./nv-gputune.py -s
```

***4. Reset to factory defaults***

```bash
sudo ./nv-gputune.py --reset
```

---

## Persistence Across Reboots

Settings applied through NVML remain active until the next reboot and are automatically reset by the driver on restart.
To apply your tuning profile automatically at boot, you can create a simple systemd service:

```Ini
# /etc/systemd/system/nv-gputune.service
[Unit]
Description=Nvidia GPU Tuning
After=multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /path/to/nv-gputune.py -p 100 -c 300 1860 -o 100
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```Bash
sudo systemctl enable --now nv-gputune.service
```

---

## Disclaimer

Modifying power limits, clock speeds, and clock offsets is done at your own risk. Excessive offsets may cause rendering artifacts or driver/system crashes; in that case, rebooting or running --reset will restore stock behavior.
