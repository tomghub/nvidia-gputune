#install script for Batocera

is_batocera() {
    if [ -r /etc/os-release ] && grep -qiE '^(ID|NAME)=.*batocera' /etc/os-release; then
        return 0
    fi
    [ -d /userdata/system ] && command -v batocera-es-swissknife >/dev/null 2>&1
}


if ! is_batocera; then
    echo "This script requires Batocera." >&2
    exit 1
fi


mkdir -p /userdata/system/add-ons /userdata/system/services
curl -fsSL -o /userdata/system/add-ons/nv-gputune.py https://raw.githubusercontent.com/tomghub/nvidia-gputune/main/nv-gputune.py
curl -fsSL -o /userdata/system/services/nv_gputune https://raw.githubusercontent.com/tomghub/nvidia-gputune/main/nv_gputune

chmod +x /userdata/system/add-ons/nv-gputune.py
chmod +x /userdata/system/services/nv_gputune

batocera-services enable nv_gputune
batocera-services start nv_gputune

echo "nvidia-gputune installed."
