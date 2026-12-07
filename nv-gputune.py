#!/usr/bin/env python3
#Drafted with Google AI assistance, reviewed and tested on hardware

import argparse
import ctypes
import sys

NVML_PATHS = ("/usr/lib/libnvidia-ml.so.1", "libnvidia-ml.so.1")

NVML_CLOCK_GRAPHICS = 0
NVML_CLOCK_MEM = 2
NVML_TEMPERATURE_GPU = 0


class NvmlUtilization(ctypes.Structure):
    _fields_ = [
        ("gpu", ctypes.c_uint),
        ("memory", ctypes.c_uint),
    ]


def load_nvml():
    for path in NVML_PATHS:
        try:
            lib = ctypes.CDLL(path)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("libnvidia-ml.so.1 konnte nicht geladen werden.")

    lib.nvmlInit.restype = ctypes.c_int
    lib.nvmlShutdown.restype = ctypes.c_int
    lib.nvmlErrorString.argtypes = [ctypes.c_int]
    lib.nvmlErrorString.restype = ctypes.c_char_p

    lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
    lib.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
    lib.nvmlDeviceGetName.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
    lib.nvmlDeviceGetName.restype = ctypes.c_int

    # Power
    lib.nvmlDeviceSetPowerManagementLimit.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    lib.nvmlDeviceSetPowerManagementLimit.restype = ctypes.c_int
    lib.nvmlDeviceGetPowerManagementLimit.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetPowerManagementLimit.restype = ctypes.c_int
    lib.nvmlDeviceGetPowerManagementDefaultLimit.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetPowerManagementDefaultLimit.restype = ctypes.c_int
    lib.nvmlDeviceGetPowerManagementLimitConstraints.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
    ]
    lib.nvmlDeviceGetPowerManagementLimitConstraints.restype = ctypes.c_int
    lib.nvmlDeviceGetPowerUsage.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetPowerUsage.restype = ctypes.c_int

    # Clocks & Offset
    lib.nvmlDeviceSetGpuLockedClocks.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    lib.nvmlDeviceSetGpuLockedClocks.restype = ctypes.c_int
    lib.nvmlDeviceResetGpuLockedClocks.argtypes = [ctypes.c_void_p]
    lib.nvmlDeviceResetGpuLockedClocks.restype = ctypes.c_int
    lib.nvmlDeviceSetGpcClkVfOffset.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.nvmlDeviceSetGpcClkVfOffset.restype = ctypes.c_int
    lib.nvmlDeviceGetGpcClkVfOffset.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    lib.nvmlDeviceGetGpcClkVfOffset.restype = ctypes.c_int
    lib.nvmlDeviceGetClockInfo.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetClockInfo.restype = ctypes.c_int

    # Sensorik & Auslastung
    lib.nvmlDeviceGetTemperature.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetTemperature.restype = ctypes.c_int
    lib.nvmlDeviceGetFanSpeed.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    lib.nvmlDeviceGetFanSpeed.restype = ctypes.c_int
    lib.nvmlDeviceGetUtilizationRates.argtypes = [ctypes.c_void_p, ctypes.POINTER(NvmlUtilization)]
    lib.nvmlDeviceGetUtilizationRates.restype = ctypes.c_int
    lib.nvmlDeviceGetPerformanceState.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    lib.nvmlDeviceGetPerformanceState.restype = ctypes.c_int

    return lib


def check_rc(lib, rc, action):
    if rc != 0:
        err = lib.nvmlErrorString(rc)
        msg = err.decode("utf-8", errors="replace") if err else f"Code {rc}"
        hint = " (Mit sudo ausführen?)" if "permission" in msg.lower() else ""
        raise RuntimeError(f"{action} fehlgeschlagen: {msg}{hint}")


def query_val(fn, *args):
    """Führt eine NVML-Abfrage sicher aus und gibt None zurück, falls nicht unterstützt."""
    rc = fn(*args)
    return rc == 0


def print_status(lib, handle, gpu_index):
    name_buf = ctypes.create_string_buffer(96)
    gpu_name = name_buf.value.decode("utf-8", errors="replace") if query_val(lib.nvmlDeviceGetName, handle, name_buf, 96) else "unknown GPU"

    gfx_clk = ctypes.c_uint()
    mem_clk = ctypes.c_uint()
    cur_off = ctypes.c_int()
    pwr_mw = ctypes.c_uint()
    lim_mw = ctypes.c_uint()
    def_mw = ctypes.c_uint()
    min_mw = ctypes.c_uint()
    max_mw = ctypes.c_uint()
    temp = ctypes.c_uint()
    fan = ctypes.c_uint()
    pstate = ctypes.c_int()
    util = NvmlUtilization()

    gfx_str = f"{gfx_clk.value} MHz" if query_val(lib.nvmlDeviceGetClockInfo, handle, NVML_CLOCK_GRAPHICS, ctypes.byref(gfx_clk)) else "N/A"
    mem_str = f"{mem_clk.value} MHz" if query_val(lib.nvmlDeviceGetClockInfo, handle, NVML_CLOCK_MEM, ctypes.byref(mem_clk)) else "N/A"
    off_str = f"{cur_off.value:+d} MHz" if query_val(lib.nvmlDeviceGetGpcClkVfOffset, handle, ctypes.byref(cur_off)) else "N/A"

    pwr_str = f"{pwr_mw.value / 1000:.1f} W" if query_val(lib.nvmlDeviceGetPowerUsage, handle, ctypes.byref(pwr_mw)) else "N/A"
    lim_str = f"{lim_mw.value / 1000:.1f} W" if query_val(lib.nvmlDeviceGetPowerManagementLimit, handle, ctypes.byref(lim_mw)) else "N/A"
    def_str = f"{def_mw.value / 1000:.1f} W" if query_val(lib.nvmlDeviceGetPowerManagementDefaultLimit, handle, ctypes.byref(def_mw)) else "N/A"
    range_str = (
        f"{min_mw.value / 1000:.0f}–{max_mw.value / 1000:.0f} W"
        if query_val(lib.nvmlDeviceGetPowerManagementLimitConstraints, handle, ctypes.byref(min_mw), ctypes.byref(max_mw))
        else "N/A"
    )

    temp_str = f"{temp.value} °C" if query_val(lib.nvmlDeviceGetTemperature, handle, NVML_TEMPERATURE_GPU, ctypes.byref(temp)) else "N/A"
    fan_str = f"{fan.value} %" if query_val(lib.nvmlDeviceGetFanSpeed, handle, ctypes.byref(fan)) else "N/A"
    pstate_str = f"P{pstate.value}" if query_val(lib.nvmlDeviceGetPerformanceState, handle, ctypes.byref(pstate)) else "N/A"
    util_str = (
        f"{util.gpu} % (Mem-Ctrl: {util.memory} %)"
        if query_val(lib.nvmlDeviceGetUtilizationRates, handle, ctypes.byref(util))
        else "N/A"
    )

    print(f"=== GPU {gpu_index}: {gpu_name} ===")
    print(f"Load        : {util_str} | P-State: {pstate_str}")
    print(f"GPU-Clock   : {gfx_str} | VRAM-Clock: {mem_str}")
    print(f"Core-Offset : {off_str}")
    print(f"Power       : {pwr_str} / Limit: {lim_str} (Standard: {def_str}, Range: {range_str})")
    print(f"Temperature : {temp_str} | Fan-speed: {fan_str}")


def configure_gpu(
    gpu_index=0,
    power_watts=None,
    min_clock=None,
    max_clock=None,
    offset_mhz=None,
    reset=False,
    status=False,
):
    lib = load_nvml()
    check_rc(lib, lib.nvmlInit(), "nvmlInit")

    try:
        handle = ctypes.c_void_p()
        check_rc(lib, lib.nvmlDeviceGetHandleByIndex_v2(gpu_index, ctypes.byref(handle)), "GetHandle")

        if reset:
            default_mw = ctypes.c_uint()
            check_rc(
                lib,
                lib.nvmlDeviceGetPowerManagementDefaultLimit(handle, ctypes.byref(default_mw)),
                "GetDefaultPowerLimit",
            )
            check_rc(lib, lib.nvmlDeviceSetPowerManagementLimit(handle, default_mw.value), "ResetPowerLimit")
            check_rc(lib, lib.nvmlDeviceResetGpuLockedClocks(handle), "ResetLockedClocks")
            check_rc(lib, lib.nvmlDeviceSetGpcClkVfOffset(handle, 0), "ResetOffset")
            print(f"Reset ready: Powerlimit={default_mw.value // 1000} W, reverted clock speeds, Offset=0 MHz")

        if power_watts is not None:
            limit_mw = int(round(power_watts * 1000))
            check_rc(lib, lib.nvmlDeviceSetPowerManagementLimit(handle, limit_mw), "SetPowerLimit")
            cur_mw = ctypes.c_uint()
            check_rc(lib, lib.nvmlDeviceGetPowerManagementLimit(handle, ctypes.byref(cur_mw)), "GetPowerLimit")
            print(f"Powerlimit changed: {cur_mw.value / 1000:.1f} W ({cur_mw.value} mW)")

        if min_clock is not None and max_clock is not None:
            check_rc(lib, lib.nvmlDeviceSetGpuLockedClocks(handle, min_clock, max_clock), "SetLockedClocks")
            print(f"Clockspeed limited to: {min_clock} - {max_clock} MHz")

        if offset_mhz is not None:
            check_rc(lib, lib.nvmlDeviceSetGpcClkVfOffset(handle, offset_mhz), "SetOffset")
            cur_off = ctypes.c_int()
            check_rc(lib, lib.nvmlDeviceGetGpcClkVfOffset(handle, ctypes.byref(cur_off)), "GetOffset")
            print(f"Core-Offset changed: {cur_off.value:+d} MHz")

        if status:
            print_status(lib, handle, gpu_index)
    finally:
        lib.nvmlShutdown()


def main():
    parser = argparse.ArgumentParser(description="Nvidia GPU Tuning & Monitoring over NVML")
    parser.add_argument("-g", "--gpu", type=int, default=0, help="GPU-Index (Standard: 0)")
    parser.add_argument("-p", "--power", type=float, help="Powerlimit in Watt (z. B. 100)")
    parser.add_argument(
        "-c",
        "--clocks",
        type=int,
        nargs=2,
        metavar=("MIN", "MAX"),
        help="Limit max GPU clock in MHz (i.e. 300 1860)",
    )
    parser.add_argument("-o", "--offset", type=int, help="Core-Offset in MHz (i.e. 100)")
    parser.add_argument("-r", "--reset", action="store_true", help="Reset to defaults")
    parser.add_argument("-s", "--status", action="store_true", help="Show actual values from sensors")

    args = parser.parse_args()

    no_action = not any([args.power is not None, args.clocks is not None, args.offset is not None, args.reset, args.status])
    show_status = args.status or no_action
    min_clk, max_clk = args.clocks if args.clocks else (None, None)

    try:
        configure_gpu(
            gpu_index=args.gpu,
            power_watts=args.power,
            min_clock=min_clk,
            max_clock=max_clk,
            offset_mhz=args.offset,
            reset=args.reset,
            status=show_status,
        )
        if no_action:
            print("\n(Show all options: ./gpu_tune.py -h)")
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

