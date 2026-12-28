#!/bin/sh
# nvidia-gputune install script for Batocera 38+
# script needs batocera-services which was implemented in Batocera 38
set -eu

REPO="https://raw.githubusercontent.com/tomghub/nvidia-gputune/main"

ADDON_DIR="/userdata/system/add-ons"
SERVICE_DIR="/userdata/system/services"

SCRIPT_NAME="nv-gputune.py"
SERVICE_NAME="nv_gputune"

SCRIPT_BIN="${ADDON_DIR}/${SCRIPT_NAME}"
SERVICE_BIN="${SERVICE_DIR}/${SERVICE_NAME}"

is_batocera() {
    [ -r /usr/share/batocera/batocera.version ] && [ -d /userdata/system ]
}

has_nvidia_gpu() {
    for gpu in /proc/driver/nvidia/gpus/*; do
        if [ -e "$gpu" ]; then
            return 0
        fi
    done
    return 1
}

if ! is_batocera; then
    echo "This script requires Batocera." >&2
    exit 1
fi

# check if python3 and batocera-services exists
for cmd in python3 batocera-services; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Missing required command: $cmd" >&2
        exit 1
    fi
done

if ! has_nvidia_gpu; then
    echo "No NVIDIA card found." >&2
    exit 1
fi

mkdir -p "$ADDON_DIR" "$SERVICE_DIR"

curl -fsSL -o "$SCRIPT_BIN" "${REPO_RAW}/${SCRIPT_NAME}"
curl -fsSL -o "$SERVICE_BIN" "${REPO_RAW}/${SERVICE_NAME}"

chmod +x "$SCRIPT_BIN" "$SERVICE_BIN"

batocera-services enable "$SERVICE_NAME"
batocera-services restart "$SERVICE_NAME" 2>/dev/null || batocera-services start "$SERVICE_NAME"

echo "nvidia-gputune installed."
