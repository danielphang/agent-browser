"""V285-1 premise 2, measured on this Mac: the monotonic clock Chrome's TimeTicks and Python's time.monotonic() read
(mach_absolute_time) stops while the machine sleeps, the wall clock does not. mach_continuous_time keeps counting
through sleep, so continuous - absolute = total sleep since boot."""
import ctypes, ctypes.util, subprocess, time

lib = ctypes.CDLL(ctypes.util.find_library("System"))
lib.mach_absolute_time.restype = lib.mach_continuous_time.restype = ctypes.c_uint64


class Timebase(ctypes.Structure):
    _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]


tb = Timebase()
lib.mach_timebase_info(ctypes.byref(tb))
s = lambda ticks: ticks * tb.numer / tb.denom / 1e9
absolute, continuous, wall = s(lib.mach_absolute_time()), s(lib.mach_continuous_time()), time.time()
boot = int(subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout.split("sec = ")[1].split(",")[0])
print("time.monotonic clock:", time.get_clock_info("monotonic"))
print(f"mach_absolute_time   (stops in sleep): {absolute:12.1f} s since boot")
print(f"mach_continuous_time (counts sleep):   {continuous:12.1f} s since boot")
print(f"wall clock - kern.boottime:            {wall - boot:12.1f} s since boot")
print(f"slept since boot (continuous - absolute): {continuous - absolute:.1f} s = {(continuous - absolute) / 3600:.1f} h")
for key in ("kern.sleeptime", "kern.waketime"):
    print(key, subprocess.run(["sysctl", "-n", key], capture_output=True, text=True).stdout.strip())
